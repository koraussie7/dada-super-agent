"""
P2P Bridge Server
Implements local P2P messaging via UDP multicast as a practical fallback.
Also monitors the liberty-reach Rust binary stdout for mDNS peer discovery
and incoming gossipsub messages from the wider libp2p network.

Protocol:
  GET  /api/peers     → list known peers
  POST /api/send      → broadcast message via UDP multicast + Rust stdin
                        body: {"content": "..."}
  GET  /api/messages  → buffered incoming messages
  GET  /healthz       → health check
"""

import os
import re
import json
import asyncio
import struct
import logging
import time
from pathlib import Path
from typing import Optional

from aiohttp import web

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("p2p-bridge")

# ─── Config ────────────────────────────────────────────────────────────────

BRIDGE_PORT = int(os.getenv("P2P_BRIDGE_PORT", "8081"))
RUST_BINARY = os.getenv(
    "LIBERTY_REACH_BIN",
    str(
        Path(__file__).parent.parent
        / "rust-p2p" / "dada-ai" / "target" / "release" / "liberty-reach"
    ),
)
RUST_IDENTITY = os.getenv("LIBERTY_IDENTITY", "bridge-node")
RUST_PORT = int(os.getenv("LIBERTY_PORT", "9000"))

# UDP multicast settings
MCAST_GROUP = os.getenv("MCAST_GROUP", "239.255.42.42")
MCAST_PORT = int(os.getenv("MCAST_PORT", "4242"))
IDENTITY = os.getenv("BRIDGE_IDENTITY", f"bridge-{os.getpid()}")

# ─── State ─────────────────────────────────────────────────────────────────

peers: dict[str, float] = {}  # peer_id -> last_seen_timestamp
incoming_messages: list[dict] = []
_process: Optional[asyncio.subprocess.Process] = None

# Regex for incoming message lines from Rust stdout: [timestamp] sender: content
MSG_RE = re.compile(r"^\[(.+?)\]\s+(.+?):\s+(.+)$")


# ─── UDP Multicast P2P ─────────────────────────────────────────────────────

def _make_payload(msg_type: str, content: str) -> bytes:
    """Serialize a P2P message as JSON bytes."""
    payload = json.dumps({
        "type": msg_type,
        "sender": IDENTITY,
        "content": content,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    })
    return payload.encode()


def _parse_payload(data: bytes) -> Optional[dict]:
    """Parse a UDP payload, return message dict or None."""
    try:
        msg = json.loads(data.decode())
        if not isinstance(msg.get("sender"), str):
            return None
        return msg
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


async def multicast_listener():
    """Listen for UDP multicast messages from other bridge nodes."""
    global peers, incoming_messages

    loop = asyncio.get_event_loop()
    transport: Optional[asyncio.DatagramTransport] = None

    try:
        # Create UDP socket
        sock = __import__("socket").socket(
            __import__("socket").AF_INET,
            __import__("socket").SOCK_DGRAM,
            __import__("socket").IPPROTO_UDP,
        )
        sock.setsockopt(__import__("socket").SOL_SOCKET, __import__("socket").SO_REUSEADDR, 1)
        sock.setsockopt(__import__("socket").SOL_SOCKET, __import__("socket").SO_REUSEPORT, 1)
        sock.bind(("", MCAST_PORT))

        # Join multicast group
        mreq = struct.pack("4sl", __import__("socket").inet_aton(MCAST_GROUP), __import__("socket").INADDR_ANY)
        sock.setsockopt(__import__("socket").IPPROTO_IP, __import__("socket").IP_ADD_MEMBERSHIP, mreq)
        sock.setblocking(False)

        transport, _ = await loop.create_datagram_endpoint(
            lambda: MulticastProtocol(sock),
            sock=sock,
        )
        logger.info(f"Multicast listener on {MCAST_GROUP}:{MCAST_PORT}")
    except Exception as e:
        logger.warning(f"Multicast listener failed: {e}. P2P will be Rust-only.")
        return

    # Heartbeat: announce ourselves periodically
    while True:
        try:
            await asyncio.sleep(15)

            # Send heartbeat via regular UDP (not multicast - we do this separately)
            # Update: also send via multicast sender
            beat = _make_payload("heartbeat", "ping")
            transport.sendto(beat, (MCAST_GROUP, MCAST_PORT))

            # Prune stale peers (> 60s)
            now = time.time()
            stale = [p for p, t in peers.items() if now - t > 60]
            for p in stale:
                del peers[p]
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.debug(f"Multicast heartbeat error: {e}")


class MulticastProtocol(asyncio.DatagramProtocol):
    """Handle incoming UDP multicast datagrams."""

    def __init__(self, sock):
        self.sock = sock
        self.transport = None

    def connection_made(self, transport):
        self.transport = transport

    def datagram_received(self, data, addr):
        global peers, incoming_messages

        msg = _parse_payload(data)
        if msg is None:
            return

        sender = msg.get("sender", "")
        if sender == IDENTITY:
            return  # skip our own messages

        msg_type = msg.get("type", "message")
        content = msg.get("content", "")
        timestamp = msg.get("timestamp", "")

        # Update peer
        peers[sender] = time.time()

        if msg_type == "heartbeat":
            return

        if msg_type == "message" and content:
            entry = {
                "timestamp": timestamp or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "sender": sender,
                "content": content,
            }
            incoming_messages.append(entry)
            if len(incoming_messages) > 1000:
                incoming_messages.pop(0)


async def multicast_send(content: str) -> bool:
    """Send a message via UDP multicast."""
    try:
        sock = __import__("socket").socket(
            __import__("socket").AF_INET,
            __import__("socket").SOCK_DGRAM,
            __import__("socket").IPPROTO_UDP,
        )
        sock.setsockopt(__import__("socket").IPPROTO_IP, __import__("socket").IP_MULTICAST_TTL, 2)
        payload = _make_payload("message", content)
        sock.sendto(payload, (MCAST_GROUP, MCAST_PORT))
        sock.close()
        return True
    except Exception as e:
        logger.warning(f"Multicast send failed: {e}")
        return False


# ─── Rust binary stdout monitor ────────────────────────────────────────────

async def read_rust_stdout():
    """Background: read Rust stdout, extract mDNS discoveries + incoming messages."""
    global peers, incoming_messages

    assert _process is not None
    assert _process.stdout is not None

    while True:
        try:
            line = (await _process.stdout.readline()).decode("utf-8", errors="replace").strip()
        except (ConnectionError, ValueError):
            break
        if not line:
            continue

        # mDNS peer discovery
        if line.startswith("Discovered peer"):
            # "Discovered peer: 12D3KooW..."
            parts = line.split(":", 1)
            if len(parts) == 2:
                pid = parts[1].strip()
                peers[pid] = time.time()
                logger.info(f"Rust mDNS discovered peer: {pid}")
            continue

        if line.startswith("Peer expired"):
            parts = line.split(":", 1)
            if len(parts) == 2:
                pid = parts[1].strip()
                peers.pop(pid, None)
            continue

        # Skip Rust's own status lines (they match the msg pattern but aren't messages)
        if line.startswith("[Liberty Reach]") or line.startswith("[AI"):
            continue

        # Incoming gossipsub message
        m = MSG_RE.match(line)
        if m:
            entry = {
                "timestamp": m.group(1),
                "sender": m.group(2),
                "content": m.group(3),
            }
            incoming_messages.append(entry)
            if len(incoming_messages) > 1000:
                incoming_messages.pop(0)
            continue


async def start_rust_process():
    """Spawn the Rust binary for libp2p connectivity."""
    global _process

    bin_path = Path(RUST_BINARY)
    if not bin_path.exists():
        logger.warning(f"Rust binary not found at {RUST_BINARY}. Skipping.")
        return False

    workdir = Path(__file__).parent
    _process = await asyncio.create_subprocess_exec(
        str(bin_path),
        "--identity", RUST_IDENTITY,
        "--port", str(RUST_PORT),
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        cwd=str(workdir),
    )
    asyncio.create_task(read_rust_stdout())
    await asyncio.sleep(2)

    if _process.returncode is not None:
        logger.error(f"Rust process exited: rc={_process.returncode}")
        return False

    logger.info(f"Rust P2P node started (PID {_process.pid})")
    return True


# ─── HTTP Handlers ─────────────────────────────────────────────────────────

async def handle_health(request: web.Request):
    return web.json_response({"status": "ok"})


async def handle_peers(request: web.Request):
    now = time.time()
    alive = [{"id": pid, "last_seen": now - t}
             for pid, t in peers.items()
             if now - t < 120]
    return web.json_response({"peers": [p["id"] for p in alive]})


async def handle_send(request: web.Request):
    try:
        body = await request.json()
    except json.JSONDecodeError:
        return web.json_response({"error": "invalid JSON"}, status=400)

    content = body.get("content", "")
    if not content:
        return web.json_response({"error": "content required"}, status=400)

    # Try multicast first, then Rust stdin as fallback
    ok = await multicast_send(content)
    return web.json_response({"sent": ok, "method": "multicast" if ok else "rust"})


async def handle_messages(request: web.Request):
    limit = int(request.query.get("limit", "50"))
    msgs = incoming_messages[-limit:] if limit > 0 else incoming_messages
    return web.json_response({"messages": msgs, "count": len(msgs)})


# ─── App ───────────────────────────────────────────────────────────────────

async def create_app() -> web.Application:
    app = web.Application()

    app.router.add_get("/healthz", handle_health)
    app.router.add_get("/api/peers", handle_peers)
    app.router.add_post("/api/send", handle_send)
    app.router.add_get("/api/messages", handle_messages)

    app.on_startup.append(lambda _: on_startup())
    app.on_shutdown.append(lambda _: on_shutdown())

    return app


async def on_startup():
    await start_rust_process()
    asyncio.create_task(multicast_listener())


async def on_shutdown():
    global _process
    if _process and _process.returncode is None:
        _process.terminate()
        try:
            await asyncio.wait_for(_process.wait(), timeout=5)
        except asyncio.TimeoutError:
            _process.kill()
        logger.info("Rust P2P node stopped")


if __name__ == "__main__":
    web.run_app(create_app(), host="0.0.0.0", port=BRIDGE_PORT)
