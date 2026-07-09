# P2P Bug: Missing Swarm Event Loop (2026-05-21)

## Symptom
Multiple app instances connect on the same LAN/WAN, but `get_connected_peers()` always returns empty. Messages can be sent (via gossipsub publish) but are never received by other peers. No mDNS discoveries fire.

## Root Cause
The `P2PSwarm` is created in `lib.rs` → `api/liberty_api.rs::init()` and stored in `Arc<RwLock<P2PSwarm>>`, but **no background task polls the swarm**. In libp2p, the swarm must be continuously polled via `swarm.next().await` (from `futures::StreamExt`) for *any* network I/O to occur — including:

- mDNS peer discovery
- Incoming TCP/QUIC connections
- Kademlia query responses
- Gossipsub message delivery

Without the event loop, the swarm is a silent dead object: it can `dial()` out and `publish()` to gossipsub (because those are fire-and-forget writes), but it never processes incoming data.

## Affected Files

| File | Role |
|------|------|
| `rust/src/api/liberty_api.rs` | `init()` creates swarm but doesn't spawn event loop |
| `rust/src/p2p/swarm.rs` | `P2PSwarm` wraps the libp2p swarm correctly — `new()`, `publish_message()`, `dial()`, `get_connected_peers()` all work in isolation |
| `rust/src/p2p/` | Module structure is clean; no missing code in the behaviour definition |

## The Fix (Conceptual)

In `liberty_api.rs`, after `P2PSwarm::new()` succeeds:

1. Create two `flume` channels: one for app→event-loop (outgoing messages), one for event-loop→app (incoming messages).
2. Spawn a `tokio::spawn` background task that runs:
   ```rust
   loop {
       tokio::select! {
           event = swarm_handle.write().await.swarm().next() => {
               // Handle SwarmEvent: mDNS discoveries, gossipsub messages, etc.
           }
           app_msg = msg_rx.recv_async() => {
               // Send user messages via gossipsub publish
           }
       }
   }
   ```
3. Store the `flume::Receiver<ReceivedMessage>` in `LibertyCore` so Flutter can poll it non-blockingly.
4. Replace direct `swarm.write().await.publish_message()` in `send_message()` with a channel send.
5. The existing `connect_to_peer()` (direct dial) is fine to keep as-is since it's fire-and-forget.

## Why It Happened

The codebase was built incrementally:
1. First: P2PSwarm + gossipsub behaviour + direct `publish()` calls (works for one-way send)
2. Next: Flutter Rust Bridge integration wrapping everything in `Arc<RwLock<>>`
3. Missing: The event loop — because sending works, the gap is invisible until someone tests two-way communication

## Verification

After fixing:
```rust
// Call this periodically from Flutter:
pub async fn get_connected_peers() -> Vec<String> {
    let core = INSTANCE.read().await;
    match &core.swarm {
        Some(swarm) => {
            let peers = swarm.read().await.get_connected_peers();
            peers.iter().map(|p| p.to_string()).collect()
        }
        None => vec![],
    }
}
```
Should return at least 1 peer when another instance is on the same LAN (mDNS discovery) or manually dialed.

## See Also

- `rust-libp2p-development` skill — full event loop pattern code
- `swarm.rs` — the P2P behaviour definition and swarm construction (already correct)
