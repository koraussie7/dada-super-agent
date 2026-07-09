#!/usr/bin/env python3
"""
OmniWorker (만능 워커) — OpenClaw 대체 백그라운드 워커
=================================================
역할: Rust 빌드 관리, P2P 모니터링, FastAPI 헬스체크, 백그라운드 태스크 처리
실행: python3 omni_worker.py (백그라운드 데몬)
"""

import json, os, sys, time, subprocess, threading, logging, signal
from pathlib import Path
from datetime import datetime
from typing import Optional

# ── Config ──────────────────────────────────────────────────────────────────
WORKER_NAME = "omni-worker"
WORKER_VERSION = "0.1.0"
HEARTBEAT_INTERVAL = 30       # 상태 보고 간격 (초)
RUST_BUILD_CHECK = 120        # Rust 변경 감지 간격 (초)
FASTAPI_CHECK = 30            # FastAPI 헬스체크 간격 (초)
STATUS_FILE = "/var/www/privseai/puter-apps/progress-dashboard/omni-worker.json"
LOG_DIR = Path("/var/log/omni-worker")
CARGO = os.environ.get("CARGO", "/root/.cargo/bin/cargo")
RUST_DIR = Path(os.environ.get("RUST_DIR", "/root/DADA-AI/rust_core"))
SERVER_DIR = Path("/root/DADA-AI/server")
FLUTTER_RUST_DIR = Path("/root/DADA-AI/flutter_app/rust")

log_dir = LOG_DIR
log_dir.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(log_dir / "worker.log"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger("omni-worker")

# ── Shared State ────────────────────────────────────────────────────────────
class WorkerState:
    def __init__(self):
        self.running = True
        self.rust_binary_exists = False
        self.rust_last_build = None
        self.rust_build_status = "unknown"
        self.rust_source_hash = ""
        self.fastapi_status = "unknown"
        self.fastapi_last_check = None
        self.p2p_status = "inactive"
        self.tasks_completed = 0
        self.tasks_failed = 0
        self.uptime_start = time.time()
        self.last_heartbeat = time.time()
        self.current_task = None

state = WorkerState()

# ── Helpers ──────────────────────────────────────────────────────────────────
def run_cmd(cmd: list, timeout: int = 60, cwd: Optional[str] = None) -> tuple:
    """Run a shell command, return (stdout, stderr, exit_code)."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.stdout.strip(), r.stderr.strip(), r.returncode
    except subprocess.TimeoutExpired:
        return "", "TIMEOUT", -1
    except Exception as e:
        return "", str(e), -1

def ts() -> str:
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

def duration_str(seconds: float) -> str:
    h, rem = divmod(int(seconds), 3600)
    m, s = divmod(rem, 60)
    if h > 0: return f"{h}h {m}m"
    if m > 0: return f"{m}m {s}s"
    return f"{s}s"

# ── Rust Manager ────────────────────────────────────────────────────────────
def check_rust_source_hash() -> str:
    """Get a quick hash of all .rs files to detect changes."""
    try:
        out, _, _ = run_cmd(
            ["find", str(RUST_DIR / "src"), "-name", "*.rs", "-exec", "md5sum", "{}", "+"],
            timeout=15
        )
        # Aggregate hash
        agg, _, _ = run_cmd(
            ["md5sum"], timeout=5, cwd=str(RUST_DIR)
        )
        return out
    except:
        return ""

def check_rust_binary() -> bool:
    """Check if Rust release binary exists."""
    return (RUST_DIR / "target" / "release" / "liberty-reach").exists()

def build_rust() -> tuple:
    """Build Rust release binary."""
    log.info("🦀 Building Rust core...")
    state.current_task = "rust-build"
    out, err, code = run_cmd(
        [CARGO, "build", "--release"],
        timeout=600,
        cwd=str(RUST_DIR)
    )
    state.current_task = None
    if code == 0:
        log.info("✅ Rust build succeeded")
        state.rust_build_status = "success"
        state.rust_last_build = ts()
        state.tasks_completed += 1
    else:
        log.error(f"❌ Rust build failed: {err[:200]}")
        state.rust_build_status = "failed"
        state.tasks_failed += 1
    return out, err, code

def rust_watch_loop():
    """Periodically check for source changes and auto-build."""
    last_hash = ""
    while state.running:
        try:
            current_hash = check_rust_source_hash()
            binary_exists = check_rust_binary()
            state.rust_binary_exists = binary_exists

            if current_hash and current_hash != last_hash:
                log.info("🔄 Rust source changed, scheduling build...")
                if not binary_exists:
                    log.info("⏩ No binary exists yet, building fresh...")
                    build_rust()
                else:
                    log.info("⏩ Binary exists, will build if stale")

            last_hash = current_hash or last_hash
            time.sleep(RUST_BUILD_CHECK)
        except Exception as e:
            log.error(f"Rust watch error: {e}")
            time.sleep(30)

# ── FastAPI Monitor ─────────────────────────────────────────────────────────
def check_fastapi() -> bool:
    """Check if FastAPI server is healthy."""
    try:
        import urllib.request
        req = urllib.request.Request("http://localhost:8000/health", method="GET")
        resp = urllib.request.urlopen(req, timeout=5)
        state.fastapi_status = "healthy" if resp.status == 200 else "degraded"
        state.fastapi_last_check = ts()
        return resp.status == 200
    except Exception as e:
        state.fastapi_status = "unreachable"
        state.fastapi_last_check = ts()
        return False

def fastapi_monitor_loop():
    """Monitor FastAPI server health."""
    while state.running:
        try:
            check_fastapi()
            time.sleep(FASTAPI_CHECK)
        except Exception as e:
            log.error(f"FastAPI monitor error: {e}")
            time.sleep(15)

# ── P2P Monitor ─────────────────────────────────────────────────────────────
def check_p2p_status():
    """Check if any P2P process or Rust binary is running."""
    # Check if the Rust binary is running
    out, _, code = run_cmd(["pgrep", "-f", "liberty-reach"], timeout=5)
    if code == 0 and out.strip():
        state.p2p_status = "running"
    else:
        # Check if P2P port is listening (default 8000-8001)
        out2, _, _ = run_cmd(["ss", "-tlnp"], timeout=5)
        if "8000" in out2 and "liberty" in out2:
            state.p2p_status = "running"
        else:
            state.p2p_status = "inactive"

# ── Dashboard Writer ────────────────────────────────────────────────────────
def write_status():
    """Write worker status JSON for dashboard."""
    uptime = time.time() - state.uptime_start
    data = {
        "worker": {
            "name": WORKER_NAME,
            "version": WORKER_VERSION,
            "status": "running" if state.running else "stopped",
            "uptime": duration_str(uptime),
            "uptime_seconds": int(uptime),
            "heartbeat": ts(),
            "last_heartbeat": datetime.fromtimestamp(state.last_heartbeat).strftime("%Y-%m-%d %H:%M:%S UTC"),
        },
        "rust": {
            "binary_exists": state.rust_binary_exists,
            "last_build": state.rust_last_build or "never",
            "build_status": state.rust_build_status,
        },
        "fastapi": {
            "status": state.fastapi_status,
            "last_check": state.fastapi_last_check or "never",
        },
        "p2p": {
            "status": state.p2p_status,
        },
        "tasks": {
            "completed": state.tasks_completed,
            "failed": state.tasks_failed,
            "current": state.current_task,
        },
        "timestamp": ts(),
    }
    try:
        Path(STATUS_FILE).parent.mkdir(parents=True, exist_ok=True)
        Path(STATUS_FILE).write_text(json.dumps(data, indent=2))
    except Exception as e:
        log.error(f"Failed to write status: {e}")

def heartbeat_loop():
    """Periodic heartbeat + dashboard update."""
    while state.running:
        try:
            state.last_heartbeat = time.time()
            check_p2p_status()
            check_fastapi()
            write_status()
            status_emoji = "🟢" if state.fastapi_status == "healthy" else "🟡" if state.fastapi_status == "degraded" else "🔴"
            log.info(f"{status_emoji} HB | Rust={'✅' if state.rust_binary_exists else '❌'} | FastAPI={state.fastapi_status} | P2P={state.p2p_status} | Tasks={state.tasks_completed}✅/{state.tasks_failed}❌")
            time.sleep(HEARTBEAT_INTERVAL)
        except Exception as e:
            log.error(f"Heartbeat error: {e}")
            time.sleep(10)

# ── Task Executor ───────────────────────────────────────────────────────────
def run_task(task_type: str, params: dict = None) -> dict:
    """Run a specific task and return result."""
    state.current_task = task_type
    log.info(f"📋 Running task: {task_type}")
    result = {"task": task_type, "status": "unknown", "timestamp": ts()}

    try:
        if task_type == "rust-build":
            out, err, code = build_rust()
            result.update({"status": "ok" if code == 0 else "failed", "output": out[:500], "error": err[:500]})

        elif task_type == "rust-check":
            has_bin = check_rust_binary()
            source_hash = check_rust_source_hash()
            result.update({"status": "ok", "binary_exists": has_bin})

        elif task_type == "fastapi-restart":
            import subprocess as sp
            r = sp.run(["systemctl", "restart", "dada-fastapi"], capture_output=True, text=True, timeout=30)
            result.update({"status": "ok" if r.returncode == 0 else "failed"})

        elif task_type == "p2p-start":
            if check_rust_binary():
                out, err, code = run_cmd([
                    str(RUST_DIR / "target" / "release" / "liberty-reach"),
                    "--port", "8000",
                    "--identity", "worker-node"
                ], timeout=30)
                state.p2p_status = "running"
                result.update({"status": "ok"})
            else:
                result.update({"status": "failed", "error": "No Rust binary"})

        elif task_type == "health-check":
            fastapi_ok = check_fastapi()
            rust_ok = check_rust_binary()
            result.update({
                "status": "ok",
                "fastapi": state.fastapi_status,
                "rust_binary": rust_ok,
                "p2p": state.p2p_status,
            })

        else:
            result.update({"status": "unknown_task", "error": f"No handler for {task_type}"})

    except Exception as e:
        log.error(f"Task {task_type} failed: {e}")
        result.update({"status": "error", "error": str(e)})
        state.tasks_failed += 1

    state.current_task = None
    if result["status"] in ("ok", "success"):
        state.tasks_completed += 1
    elif result["status"] in ("failed", "error"):
        state.tasks_failed += 1

    return result

# ── HTTP API (minimal, for task submission) ─────────────────────────────────
def start_api_server():
    """Start a minimal HTTP API for task submission."""
    from http.server import HTTPServer, BaseHTTPRequestHandler
    import json as jmod

    class WorkerHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/health":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(jmod.dumps({"status": "ok", "worker": WORKER_NAME}).encode())
            elif self.path == "/status":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                check_p2p_status()
                write_status()
                data = Path(STATUS_FILE).read_text() if Path(STATUS_FILE).exists() else "{}"
                self.wfile.write(data.encode())
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            if self.path.startswith("/task/"):
                task_type = self.path.replace("/task/", "")
                content_len = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(content_len) if content_len else b"{}"
                params = jmod.loads(body) if body else {}
                result = run_task(task_type, params)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(jmod.dumps(result).encode())
            else:
                self.send_response(404)
                self.end_headers()

    server = HTTPServer(("127.0.0.1", 9876), WorkerHandler)
    log.info("🌐 Worker API server started on http://127.0.0.1:9876")
    server.serve_forever()

# ── Signal Handler ──────────────────────────────────────────────────────────
def handle_signal(sig, frame):
    log.info("📥 Shutdown signal received, stopping worker...")
    state.running = False
    write_status()
    sys.exit(0)

# ── Main ─────────────────────────────────────────────────────────────────────
def main():
    log.info("=" * 50)
    log.info(f"🚀 OmniWorker v{WORKER_VERSION} starting...")
    log.info(f"📁 Rust: {RUST_DIR}")
    log.info(f"📁 Server: {SERVER_DIR}")
    log.info("=" * 50)

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    # Initial checks
    check_fastapi()
    check_p2p_status()
    state.rust_binary_exists = check_rust_binary()
    state.rust_source_hash = check_rust_source_hash()
    write_status()

    log.info(f"📊 Initial status: FastAPI={state.fastapi_status} | "
             f"Rust={'✅ binary exists' if state.rust_binary_exists else '❌ no binary'} | "
             f"P2P={state.p2p_status}")

    # Start threads
    threads = [
        threading.Thread(target=rust_watch_loop, daemon=True, name="rust-watch"),
        threading.Thread(target=fastapi_monitor_loop, daemon=True, name="fastapi-mon"),
        threading.Thread(target=heartbeat_loop, daemon=True, name="heartbeat"),
        threading.Thread(target=start_api_server, daemon=True, name="api-server"),
    ]

    for t in threads:
        t.start()
        log.info(f"▶️ Thread {t.name} started")

    # Keep main thread alive
    try:
        while state.running:
            time.sleep(1)
    except KeyboardInterrupt:
        handle_signal(None, None)

if __name__ == "__main__":
    main()
