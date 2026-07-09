# Standalone Rust libp2p Node Management

The Liberty Reach system includes a standalone Rust binary at `/root/liberty-reach/` that runs full libp2p nodes (mDNS + Kademlia + Gossipsub). This is the **true decentralized P2P layer** — unlike the WebSocket relay pattern, these nodes discover each other autonomously and route messages peer-to-peer.

## Binary Build

```bash
cd /root/liberty-reach
cargo build --release
# Binary at: /root/liberty-reach/target/release/liberty-reach
# Release size: ~14MB
# Dependencies: libp2p 0.54, tokio, serde, rusqlite, clap, ed25519-dalek
```

## CLI Arguments

```
--identity <name>     Identity name (default: "liberty-reach-id")
                       Used as the node's database filename (<name>.db)
--port <port>         TCP port to listen on (default: 8000)
--bootstrap <addr>    Bootstrap node multiaddr (optional)
                       Format: /ip4/<IP>/tcp/<PORT>
--storage <type>      Storage backeend: "sqlite" (default)
```

## Launch Scripts

### start_p2p_nodes.sh

Located at `/root/liberty-reach/start_p2p_nodes.sh`:

```bash
#!/bin/bash
BINARY="/root/liberty-reach/target/release/liberty-reach"
BASE_PORT=7001
NODE_COUNT=10
PID_DIR="/root/liberty-reach/pids"
LOG_DIR="/root/liberty-reach/logs"

mkdir -p "$PID_DIR" "$LOG_DIR"
rm -f "$PID_DIR"/*.pid

# Bootstrap node (port 7001)
nohup "$BINARY" --identity "node-01" --port 7001 > "$LOG_DIR/node-01.log" 2>&1 &
echo $! > "$PID_DIR/node-01.pid"
sleep 2

# Remaining nodes (ports 7002-7010)
for i in $(seq 2 10); do
  PORT=$((7000 + i))
  ID="node-$(printf '%02d' $i)"
  nohup "$BINARY" --identity "$ID" --port "$PORT" \
    --bootstrap "/ip4/127.0.0.1/tcp/7001" \
    > "$LOG_DIR/$ID.log" 2>&1 &
  echo $! > "$PID_DIR/$ID.pid"
  sleep 1
done
```

### stop_p2p_nodes.sh

Located at `/root/liberty-reach/stop_p2p_nodes.sh` — reads PIDs from `/root/liberty-reach/pids/` and kills each process, then does a final `pgrep -f "liberty-reach.*--identity node-"` cleanup.

## Port Scheme

| Node | Port | Role |
|------|------|------|
| node-01 | 7001 | Bootstrap (no --bootstrap flag) |
| node-02 | 7002 | Peer (bootstraps to node-01) |
| node-03 | 7003 | Peer |
| node-04 | 7004 | Peer |
| node-05 | 7005 | Peer |
| node-06 | 7006 | Peer |
| node-07 | 7007 | Peer |
| node-08 | 7008 | Peer |
| node-09 | 7009 | Peer |
| node-10 | 7010 | Peer |

## Verification

```bash
# 1. Check all processes running
ps aux | grep "liberty-reach.*--identity node-" | grep -v grep | wc -l
# Expected: 10

# 2. Check logs for peer discovery
tail -5 /root/liberty-reach/logs/node-01.log
# Should show: "Discovered peer: 12D3KooW..."

# 3. Each node outputs its peer ID on startup:
# 2026-... INFO libp2p_swarm: local_peer_id=12D3KooW...
# [Liberty Reach] Node node-0X running on port 7XXX
# [Liberty Reach] AI endpoint: http://localhost:8080

# 4. mDNS discovery: nodes discover each other on the local network
#    and through the bootstrap connection.
```

## Pitfalls

- **Database files**: Each node creates `<identity>.db` in its working directory. With 10 nodes you get `node-01.db` through `node-10.db`.
- **Port conflicts**: If port 7001 is in use, bootstrap fails. Change BASE_PORT if needed.
- **Stale PIDs**: If a node crashes, its PID file remains. `stop_p2p_nodes.sh` checks `kill -0` before killing, so stale PIDs are handled gracefully.
- **Time to discover**: After startup, it takes 2-5 seconds for all nodes to discover each other via mDNS. The Kademlia bootstrap connection (for nodes 2-10) speeds this up for cross-subnet discovery.
- **No pm2 required**: These are standalone `nohup` processes, not pm2-managed. pm2 is available if you prefer process management, but simple PID files work for test scenarios.
- **Logs are append-only**: Each restart appends to the same log file. For clean logs, `rm /root/liberty-reach/logs/*.log` before starting.

## Cleanup

```bash
# Stop all nodes
bash /root/liberty-reach/stop_p2p_nodes.sh

# Remove databases (optional)
rm -f /root/liberty-reach/node-*.db

# Remove logs (optional)
rm -f /root/liberty-reach/logs/*.log
```
