# P2P WebSocket Relay Server

The Liberty Reach P2P system uses a WebSocket relay pattern: a central FastAPI server routes messages between connected peers. Each peer connects via WebSocket, and the server forwards `chat` messages to the target peer or broadcasts to all peers.

## Architecture

```
┌─────────┐    ┌─────────┐    ┌─────────┐
│ Peer A  │───▶│ Server  │◀───│ Peer B  │
│ (WS)    │    │ (Relay) │    │ (WS)    │
└─────────┘    └─────────┘    └─────────┘
                    │
                    ▼
               ┌─────────┐
               │ Peer C  │
               │ (WS)    │
               └─────────┘
```

The server maintains `active_connections: Dict[str, WebSocket]` — a simple in-memory dict keyed by `client_id`. Messages are forwarded based on their `target` field.

## Server Implementation

File: `/root/liberty-web/server.py` (endpoint at `/ws/{client_id}`)

### Key Components

**Connection storage (module-level dict):**
```python
active_connections: Dict[str, WebSocket] = {}
```

**WebSocket handler patterns:**

| Pattern | Code | Description |
|---------|------|-------------|
| Accept + store | `await websocket.accept()` + `active_connections[client_id] = websocket` | On connect, accept WS and store reference |
| Join broadcast | Loop `active_connections` items, send `peer_joined` | Notify all existing peers a new peer arrived |
| Ping/pong | On `{"type":"ping"}`, respond `{"type":"pong"}` | Keep-alive heartbeat |
| Direct chat | On `{"type":"chat","target":"peer_id","content":"..."}`, look up target in dict | Route message to specific peer |
| Broadcast | On `{"type":"chat","target":"*","content":"..."}` | Forward to ALL connected peers except sender |
| Echo/ack | Send `{"type":"ack"}` back to original sender | Confirmation of delivery |
| Leave broadcast | On `WebSocketDisconnect`, send `peer_left` to remaining | Notify peers of disconnection |
| Fallback | Non-JSON messages get `[DADA-AI] {data}` echo | Backward compatible with old test clients |

### Protocol Messages

**Client → Server:**
```json
{"type": "join", "peer_id": "test-node-abc123"}
{"type": "ping"}
{"type": "chat", "target": "*", "sender": "peer_a", "content": "Hello all!", "timestamp": "2026-05-15T05:50:00"}
{"type": "chat", "target": "peer_b", "sender": "peer_a", "content": "Hi peer_b!", "timestamp": "2026-05-15T05:50:01"}
```

**Server → Client:**
```json
{"type": "peer_joined", "peer_id": "test-node-def456"}
{"type": "peer_left", "peer_id": "test-node-def456"}
{"type": "pong"}
{"type": "chat", "sender": "peer_a", "content": "Hello all!", "timestamp": "2026-05-15T05:50:00"}
{"type": "ack", "sender": "peer_a", "content": "Hello all!", "timestamp": "2026-05-15T05:50:00"}
```

## Upgrading from Echo to Relay

The ORIGINAL WebSocket handler (old) only echoed messages back:

```python
# OLD: simple echo
await websocket.send_text(f"[DADA-AI] {data}")
```

The NEW handler (after upgrade) parses JSON and routes messages by type:

```python
# NEW: JSON routing
msg = json.loads(data)
msg_type = msg.get("type")
if msg_type == "chat":
    target = msg.get("target", "*")
    if target == "*":
        # broadcast to all
    elif target in active_connections:
        # send to specific peer
elif msg_type == "ping":
    await websocket.send_text(json.dumps({"type": "pong"}))
```

**Key change:** Import `json` module and use proper JSON parsing + dict-based routing.

## Flutter Client (p2p_service.dart)

The Flutter client connects via `WebSocketChannel`:

```dart
final wsUrl = serverUrl.replaceAll('http://', 'ws://').replaceAll('https://', 'wss://');
_channel = WebSocketChannel.connect(Uri.parse('$wsUrl/ws/$peerId'));
```

Messages received are parsed by type:
- `peer_joined` → add to `_peers` list
- `peer_left` → remove from `_peers` list
- `pong` → heartbeat received (no-op)
- All other types → emit to `_incoming` Stream for downstream consumers (LibertyBridge → ChatService)

The `peerId` is auto-generated as `peer_{random hex}` on the Flutter side.

## Multi-Node P2P Testing

### Script Location

The P2P node test script is at `/tmp/p2p_node_test.py` (lives only in the session where it was created — re-create if needed).

### Proven Metrics (Tested 2026-05-15)

A 10-node test with 7 scenarios produced these verified results:

| Metric | Value |
|--------|-------|
| Total nodes | 10 |
| Total messages exchanged | **61** |
| Average per node | 6.1 messages |
| Scenarios tested | 7/7 passed |
| Connection success | 10/10 (100%) |

### Test Scenarios (All Passed ✅)

The script creates 10 WebSocket client nodes and runs these 7 test scenarios:

| # | Test | Description | Verified |
|---|------|-------------|:--------:|
| 1 | **Direct chat** | Node-01 → Node-02: `"Hello Node-02!"` | ✅ Delivered to correct peer + ACK returned |
| 2 | **Reply** | Node-03 → Node-01: `"Hi Node-01! P2P working!"` | ✅ ACK from target |
| 3 | **Broadcast** | Node-05 sends `target: "*"` to all 9 peers | ✅ All 9 peers received, ACK to sender |
| 4 | **Targeted chat** | Node-08 → Node-03: `"Can you hear me?"` | ✅ Delivered + ACK |
| 5 | **Chain chat** | Node-01→04, Node-04→07, Node-07→10 | ✅ All 3 hops succeeded |
| 6 | **Group broadcast** | Nodes 2–5 each broadcast a group message | ✅ All peers received all 4 group messages |
| 7 | **Simultaneous send** | All 10 nodes send at once to their (i+1)%10 neighbor | ✅ All messages routed, ACKs returned, no collisions |

### Required Python Dependencies

```bash
pip install websockets
# Use the project's venv: /root/liberty-web/venv/bin/pip install websockets
```

### Running the Test

```bash
/root/liberty-web/venv/bin/python /tmp/p2p_node_test.py
```

The script:
1. Connects 10 WebSocket clients to `ws://localhost:8000/ws/{node_id}`
2. Each client sends a `join` message and listens for `peer_joined` events
3. Runs all 7 test scenarios with short delays between sends
4. Collects received messages per node
5. Prints a summary table and exits with status 0 (success) or 1 (failure)

### Key Observations from the Test

- **Peer discovery is noisy:** The `peer_joined` event fires at connect time (auto-broadcast) AND when the client sends an explicit `join` message. Each new peer causes 2x `peer_joined` events per existing peer — harmless but the log looks redundant.
- **Broadcast delivery is reliable:** All 9 non-sender peers received each broadcast message. No messages were lost in the 10-node test.
- **Simultaneous sends work:** When all 10 nodes fire messages at once, the server's single-threaded async event loop processes them sequentially — no collision, but no ordering guarantees.
- **ACK is server-generated:** The `ack` message comes from the server, not the target peer. It confirms the server received the message, not that the target processed it. True end-to-end delivery confirmation would need a client-generated ACK.

### Common Issues

- **Peer discovery duplicates:** The `peer_joined` broadcast fires both at connect time AND on explicit `join` message. Client receives duplicates → harmless but noisy.
- **Message ordering:** Since everything goes through a single event loop (no persistent storage), messages are delivered in send order. No ordering guarantees if broadcasts interleave.
- **In-memory only:** `active_connections` dict is lost on server restart. Reconnection is handled client-side with 5-second reconnect timer.
- **No persistence:** Messages are ephemeral. No message history, no store-and-forward.
- **JSON parsing errors:** Non-JSON messages fall back to `[DADA-AI]` echo for backward compatibility.
