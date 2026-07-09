# Known Issue: P2P Swarm Event Loop Missing

**Status**: Open (identified 2026-05-21)
**Severity**: Critical — peers never discovered, messages never received
**Files**: `/root/liberty-reach/flutter_app/rust/src/api/liberty_api.rs`, `/root/liberty-reach/flutter_app/rust/src/p2p/swarm.rs`

## Problem

The Rust libp2p swarm is created in `P2PSwarm::new()` and stored in `Arc<RwLock<P2PSwarm>>`, but **no background task polls the swarm**. In libp2p, the swarm must be continuously polled via `swarm.next().await` for it to process network events.

## Impact

- `get_connected_peers()` → always empty
- mDNS discovery → never fires
- Gossipsub messages → never received
- Incoming connections → never accepted

## Root Cause

In `liberty_api.rs::init()`, the swarm is created but stored without spawning an event loop:

```rust
// Current code — creates swarm but never polls it:
let swarm = P2PSwarm::new(...).await?;
core.swarm = Some(Arc::new(RwLock::new(swarm)));
// ❌ No tokio::spawn event loop!
```

## Fix

See the `rust-libp2p-development` skill for the complete fix pattern. Key changes:

1. Add two flume channels in `init()`: one for outgoing messages (Flutter→network), one for incoming (network→Flutter)
2. Spawn a background task with `tokio::spawn` that polls `swarm.next()` in a `tokio::select!` loop
3. Replace direct swarm locking with channel-based communication
4. Add `poll_incoming_messages()` for Flutter to read received messages non-blocking

## Related Files

- `/root/liberty-reach/flutter_app/rust/src/api/liberty_api.rs` — `init()`, `send_message()`, `get_connected_peers()`, `get_peer_id()`
- `/root/liberty-reach/flutter_app/rust/src/p2p/swarm.rs` — `P2PSwarm` struct, `new()`, `publish_message()`, `get_connected_peers()`
