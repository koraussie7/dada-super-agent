---
name: rust-libp2p-development
description: "Build and debug P2P networks with libp2p in Rust — swarm setup, event loops, gossipsub, mDNS, Kademlia, and common pitfalls"
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Rust, libp2p, P2P, Networking, Gossipsub, Async]
    related_skills: [systematic-debugging, dada-ai-development]
---

# Rust libp2p Development

Build P2P applications with `libp2p` in Rust: swarm lifecycle, event loop patterns, gossipsub messaging, mDNS peer discovery, Kademlia DHT, and security.

## When to Use

- User asks to create, fix, or debug a libp2p-based P2P network
- User reports "can send but cannot receive" messages in a P2P app
- User's libp2p node has no event loop or event processing
- User needs gossipsub, mDNS, or Kademlia integration

## Architecture Overview

A libp2p app has two parallel loops:

1. **Swarm event loop** — polls `swarm.next()` in a loop to process incoming connections, messages, and peer discovery
2. **Application channel** — receives messages from the app layer (e.g., user input) and publishes them via gossipsub

```
┌─────────────────────┐       flume::channel       ┌──────────────────┐
│  App (CLI/Flutter)  │ ────── AppEvent ────────▶  │  Event Loop      │
│                     │                              │  ┌────────────┐  │
│  send_message()     │                              │  │ swarm.next │  │
│                     │                              │  │ (await)    │  │
│  poll_incoming()    │ ◀──── ReceivedMessage ────── │  └────────────┘  │
└─────────────────────┘       flume::channel       └──────────────────┘
```

## Critical Pattern: The Event Loop

The **#1 mistake** in libp2p apps is having no event loop. Without it, the swarm can send messages but will **never receive** anything — no incoming connections, no gossipsub messages, no mDNS discoveries.

```rust
// WRONG — swarm created but never polled:
let swarm = SwarmBuilder::new()...build();
swarm.listen_on(...)?;
// Nobody calls swarm.next() — DEAD

// RIGHT — spawn an event loop:
use futures::StreamExt;
use libp2p::swarm::SwarmEvent;
use tokio::sync::RwLock;

pub async fn run_swarm(
    p2p_handle: Arc<RwLock<P2PSwarm>>,
    msg_rx: flume::Receiver<AppEvent>,
    msg_tx: flume::Sender<ReceivedMessage>,
    identity: Arc<String>,
) {
    loop {
        tokio::select! {
            // Incoming swarm events (network → us)
            event = async {
                let mut guard = p2p_handle.write().await;
                guard.swarm.next().await
            } => {
                if let Some(swarm_event) = event {
                    handle_swarm_event(swarm_event, &p2p_handle, &msg_tx, &identity).await;
                }
            }
            // Outgoing app messages (us → network)
            app_event = msg_rx.recv_async() => {
                match app_event {
                    Ok(AppEvent::SendMessage { content }) => {
                        let msg = serde_json::json!({
                            "type": "chat",
                            "sender": *identity,
                            "content": content,
                            "timestamp": chrono::Utc::now().to_rfc3339(),
                        });
                        let mut swarm = p2p_handle.write().await;
                        if let Err(e) = swarm.behaviour_mut().gossipsub.publish(
                            gossipsub::IdentTopic::new("chat"),
                            msg.to_string().as_bytes(),
                        ) {
                            eprintln!("Publish error: {}", e);
                        }
                    }
                    Ok(AppEvent::Shutdown) | Err(_) => break,
                }
            }
        }
    }
}
```

## Essential Primitives

### Swarm Behaviour Definition

```rust
use libp2p::swarm::NetworkBehaviour;

#[derive(NetworkBehaviour)]
pub struct P2PBehaviour {
    pub gossipsub: gossipsub::Behaviour,
    pub kademlia: kad::Behaviour<kad::store::MemoryStore>,
    pub mdns: mdns::tokio::Behaviour,
}
```

### Swarm Construction

```rust
use libp2p::{gossipsub, identity, kad, mdns, noise, swarm, tcp, yamux, PeerId};

let local_key = identity::Keypair::generate_ed25519();
let local_peer_id = PeerId::from(local_key.public());

// 1. Gossipsub config
let gossipsub_config = gossipsub::ConfigBuilder::default()
    .heartbeat_interval(Duration::from_secs(1))
    .validation_mode(gossipsub::ValidationMode::Permissive)
    .message_id_fn(|msg: &gossipsub::Message| {
        gossipsub::MessageId::new(&blake3::hash(&msg.data).as_bytes()[..20])
    })
    .build()?;

let gossipsub_behaviour = gossipsub::Behaviour::new(
    MessageAuthenticity::Signed(local_key.clone()),
    gossipsub_config,
)?;

// 2. Kademlia
let kademlia_store = kad::store::MemoryStore::new(local_peer_id);
let kademlia_behaviour = kad::Behaviour::new(local_peer_id, kademlia_store);

// 3. mDNS
let mdns_behaviour = mdns::tokio::Behaviour::new(
    mdns::Config::default(),
    local_peer_id,
)?;

let behaviour = P2PBehaviour { gossipsub: gossipsub_behaviour, kademlia: kademlia_behaviour, mdns: mdns_behaviour };

// 4. Build with noise + yamux
let mut swarm = swarm::SwarmBuilder::with_existing_identity(local_key)
    .with_tokio()
    .with_other_transport(|key| {
        let noise_config = noise::Config::new(key)?;
        let yamux_config = yamux::Config::default();
        Ok(tcp::tokio::Transport::default()
            .upgrade(libp2p::core::upgrade::Version::V1)
            .authenticate(noise_config)
            .multiplex(yamux_config)
            .boxed())
    })?
    .with_behaviour(|_| behaviour)?
    .build();

swarm.listen_on("/ip4/0.0.0.0/tcp/8000".parse()?)?;

// Subscribe to chat topic
let topic = gossipsub::IdentTopic::new("chat");
swarm.behaviour_mut().gossipsub.subscribe(&topic)?;
```

### Event Handler Structure

```rust
async fn handle_swarm_event(
    event: SwarmEvent<<P2PBehaviour as NetworkBehaviour>::ToSwarm>,
    p2p_handle: &Arc<RwLock<P2PSwarm>>,
    msg_tx: &flume::Sender<ReceivedMessage>,
    identity: &Arc<String>,
) {
    match event {
        SwarmEvent::NewListenAddr { address, .. } => {
            println!("Listening on {}", address);
        }
        SwarmEvent::Behaviour(P2PBehaviourEvent::Gossipsub(
            gossipsub::Event::Message { message, .. }
        )) => {
            let text = String::from_utf8_lossy(&message.data).to_string();
            if let Ok(parsed) = serde_json::from_str::<serde_json::Value>(&text) {
                let sender = parsed["sender"].as_str().unwrap_or("unknown");
                if sender == identity.as_str() { return; } // skip own msgs
                // Forward to app
                if let Err(e) = msg_tx.send(ReceivedMessage { ... }) {
                    eprintln!("[P2P] Failed to forward message to app: {}", e);
                }
            }
        }
        SwarmEvent::Behaviour(P2PBehaviourEvent::Mdns(
            mdns::Event::Discovered(list)
        )) => {
            for (peer, addr) in list {
                println!("Discovered: {} at {}", peer, addr);
            }
        }
        SwarmEvent::Behaviour(P2PBehaviourEvent::Mdns(
            mdns::Event::Expired(list)
        )) => {
            for (peer, _) in list {
                println!("Expired: {}", peer);
            }
        }
        _ => {}
    }
}
```

## Channel-Based Communication (Tokio + Flume)

Use `flume` channels (or `tokio::sync::mpsc`) to communicate between the app layer and the event loop:

```rust
// Two channels:
// 1. App → Event Loop (for sending messages)
let (msg_tx, msg_rx) = flume::unbounded::<AppEvent>();

// 2. Event Loop → App (for received messages)
let (incoming_tx, incoming_rx) = flume::unbounded::<ReceivedMessage>();

// Spawn event loop
tokio::spawn(async move {
    run_swarm(handle, msg_rx, incoming_tx, identity).await;
});

// App sends via channel, not by directly locking the swarm
msg_tx.send(AppEvent::SendMessage { content: text })?;

// App polls for incoming messages (non-blocking)
if let Ok(msg) = incoming_rx.try_recv() {
    // process received message
}
```

## Dependencies (Cargo.toml)

```toml
[dependencies]
libp2p = { version = "0.54", features = [
    "gossipsub", "noise", "yamux", "mdns", "kad",
    "tcp", "quic", "tokio", "macros"
] }
tokio = { version = "1", features = ["full"] }
futures = "0.3"              # for StreamExt on swarm
flume = "0.11"               # channels between app and event loop
serde_json = "1"             # JSON message serialization
chrono = { version = "0.4", features = ["serde"] }
blake3 = "1"                 # message ID hashing
anyhow = "1"                 # error handling
once_cell = "1"              # (Rust <1.80) global static
```

## Code Pattern: Peer ID Persistence

Without persistence, the `PeerId` changes on every restart, breaking DHT routing, connection re-establishment, and peer identity. Store the raw 32-byte Ed25519 secret to disk:

```rust
use std::path::PathBuf;
use libp2p::identity;

fn load_or_create_keypair(identity_name: &str) -> anyhow::Result<identity::Keypair> {
    let key_path = get_key_path(identity_name);
    if let Some(parent) = key_path.parent() {
        std::fs::create_dir_all(parent)?;
    }

    // Load existing key
    if key_path.exists() {
        let bytes = std::fs::read(&key_path)?;
        if bytes.len() == 32 {
            let mut arr = [0u8; 32];
            arr.copy_from_slice(&bytes);
            return Ok(identity::Keypair::ed25519_from_bytes(arr)
                .map_err(|e| anyhow::anyhow!("Invalid saved key: {}", e))?);
        }
    }

    // Generate new key and persist
    let keypair = identity::Keypair::generate_ed25519();
    let secret_bytes = keypair.secret().as_ref();
    if secret_bytes.len() == 32 {
        std::fs::write(&key_path, secret_bytes)?;
        println!("[P2P] Generated identity key at {:?}", key_path);
    }
    Ok(keypair)
}

fn get_key_path(identity_name: &str) -> PathBuf {
    let home = std::env::var("HOME").unwrap_or_else(|_| "/tmp".to_string());
    let safe: String = identity_name.chars()
        .map(|c| if c.is_alphanumeric() || c == '-' || c == '_' { c } else { '_' })
        .collect();
    PathBuf::from(home).join(".liberty").join("keys").join(format!("{}.key", safe))
}
```

**⚠️ Pitfall: Never derive key path from a `storage_path` (database file path)**:

```rust
// WRONG — if storage_path is a DB file path like ~/.liberty/data/peer.db:
fn get_key_path(identity_name: &str, storage_path: &str) -> PathBuf {
    let p = PathBuf::from(storage_path);
    let base = if p.is_dir() { p } else { p.parent().unwrap() };
    base.join(".liberty").join("keys").join(format!("{}.key", safe_name))
}
// Result: ~/.liberty/data/.liberty/keys/identity.key  ← WRONG nested path
```

Always use `$HOME` (or a fixed application directory) as the base for key storage, never derive it from a database file path. The `parent()` of a `.db` file is the data directory, and joining `.liberty/keys/` under it creates a duplicated `.liberty` hierarchy.

**🟡 Also: handle write failures on first key creation** — don't use `let _ = std::fs::write(...)`. A failed write means the key won't persist, and the next restart will generate a *different* key:

```rust
// BARE MINIMUM:
if let Err(e) = std::fs::write(&key_path, secret_bytes) {
    eprintln!("[P2P] WARNING: failed to persist key: {} — Peer ID will change on restart", e);
}
```

Then use it in `P2PSwarm::new()` instead of `identity::Keypair::generate_ed25519()`:

```rust
// Before (broken — new key every time):
let local_key = identity::Keypair::generate_ed25519();

// After (persistent):
let local_key = load_or_create_keypair(&identity_name)?;
let local_peer_id = PeerId::from(local_key.public());
println!("[P2P] Peer ID: {} (identity: {})", local_peer_id, identity_name);
```

## Code Pattern: Replacing `let _ =` with Error Logging

Silent error swallowing with `let _ =` is epidemic in prototype P2P codebases. Every swallowed error is a future debugging nightmare. Pattern:

```rust
// BAD — silent failure:
let _ = storage.write().await.save_message(&sender, &content, false);
let _ = swarm.publish_message(&msg.to_string());

// GOOD — logged failure:
if let Err(e) = storage.write().await.save_message(&sender, &content, false) {
    eprintln!("[Storage] Failed to save message: {}", e);
}
if let Err(e) = swarm.publish_message(&msg.to_string()) {
    eprintln!("[P2P] Failed to publish: {}", e);
}
```

Apply this to every `let _ =` in your P2P codebase — especially in:
- `publish_message()` calls (network failures)
- `save_message()` calls (storage corruption)
- `gossipsub.subscribe()` calls (discovery failures)
- Channel `send()` calls (dropped receivers)

## Flutter Rust Bridge Integration

When libp2p is used through `flutter_rust_bridge`, the event loop must be spawned as a background task via `tokio::spawn` during `init()`. Use **two flume channels** to communicate between Flutter and the Rust event loop:

```rust
// In lib.rs / liberty_api.rs — global static core
static INSTANCE: once_cell::sync::Lazy<Arc<RwLock<LibertyCore>>> = ...;

pub struct LibertyCore {
    pub swarm: Option<Arc<RwLock<P2PSwarm>>>,
    pub msg_tx: Option<flume::Sender<AppEvent>>,  // Flutter → Event Loop
    pub msg_rx: Option<flume::Receiver<ReceivedMessage>>,  // Event Loop → Flutter
    pub is_initialized: bool,
}

#[flutter_rust_bridge::frb]
pub async fn init(peer_name: String, storage_path: String) -> String {
    let mut core = INSTANCE.write().await;
    if core.is_initialized { return "already initialized".into(); }

    let swarm = P2PSwarm::new(/* ... */).await?;
    let swarm = Arc::new(RwLock::new(swarm));

    // Create channels
    let (msg_tx, msg_rx) = flume::unbounded::<AppEvent>();       // outgoing
    let (incoming_tx, incoming_rx) = flume::unbounded::<ReceivedMessage>(); // incoming

    // Spawn event loop as background task
    let handle = swarm.clone();
    let identity = Arc::new(peer_name.clone());
    tokio::spawn(async move {
        run_swarm(handle, msg_rx, incoming_tx, identity).await;
    });

    core.swarm = Some(swarm);
    core.msg_tx = Some(msg_tx);
    core.msg_rx = Some(incoming_rx);
    core.is_initialized = true;
    // ...
}

/// Non-blocking poll — Flutter calls this periodically
#[flutter_rust_bridge::frb]
pub async fn poll_incoming_message() -> Option<ReceivedMessage> {
    let core = INSTANCE.read().await;
    match &core.msg_rx {
        Some(rx) => rx.try_recv().ok(),  // non-blocking!
        None => None,
    }
}

/// Send via channel (not direct lock) to avoid deadlock with event loop
#[flutter_rust_bridge::frb]
pub async fn send_message(content: String) -> String {
    let core = INSTANCE.read().await;
    if let Some(tx) = &core.msg_tx {
        if let Err(e) = tx.send(AppEvent::SendMessage { content }) {
            eprintln!("[P2P] Failed to send via channel: {}", e);
        }
        content
    } else {
        "not initialized".into()
    }
}
```

**Key rules for Flutter bridge:**
1. **Never lock the swarm directly from a Flutter-callable function** — the event loop holds the write lock. Use channels.
2. **`try_recv()` not `recv()`** — Flutter's async runtime can't block. Use non-blocking receive.
3. **Guard against double initialization** — Flutter may call `init()` multiple times.
4. **Expose a `dispose()`** that sends `AppEvent::Shutdown` and joins the event loop task.

## Common Pitfalls

### 🔴 Event Loop Missing (Most Common)
- Symptom: nodes can send but never receive messages
- Fix: add `run_swarm()` with `tokio::select!` polling `swarm.next()`

### 🔴 Peer ID Changes Every Restart
- `identity::Keypair::generate_ed25519()` generates a new key each time
- Fix: persist the keypair to disk with `load_or_create_keypair()` and load on restart
- Impact: without persistent identity, DHT routing breaks, connections can't be re-established

### 🔴 `let _ =` Swallows All Errors
- Every `let _ = swarm.publish_message(...)` is a potential silent data loss
- Fix: replace with `if let Err(e) = ... { eprintln!(...) }` — see pattern above
- At minimum, use `if let Err(e) = ...` even if you don't handle it differently

### 🟠 Write Lock Held Across .await
```rust
// WRONG: holds write lock while awaiting the next event
let guard = p2p_handle.write().await;
guard.swarm.next().await  // blocks ALL readers for potentially minutes
```
Fix: acquire the lock inside the async block, not before it.

### 🟠 Flutter Bridge: Direct Locking from Flutter Code
```rust
// WRONG: Flutter calls this, but event loop also holds the lock → deadlock
pub async fn send_message(content: String) -> String {
    let mut s = swarm.write().await;  // DEADLOCK if event loop has write lock
    s.publish_message(&msg)
}
```
Fix: use channel-based send (see Flutter Bridge Integration section).

### 🟠 Gossipsub ValidationMode::Permissive
- Accepts all messages without signature verification
- Malicious peers can inject spam, replay messages
- Switch to `ValidationMode::Strict` or `ValidationMode::Anonymous` for production

### 🟠 No HTTP Timeout on AI Client
- If the event loop also calls an AI API, request can hang forever
- Always configure timeouts on HTTP clients used in async contexts

### 🟠 Hardcoded Endpoints
- Addresses, ports, and API URLs should be configurable
- Especially the listen address: `0.0.0.0` exposes to all interfaces

### 🟡 Thread Runtime Choice
- `#[tokio::main(flavor = "current_thread")]` + blocking SQLite operations = entire node freezes
- Use `#[tokio::main]` (multi-thread) or `spawn_blocking` for sync I/O

### 🟡 DB Path Traversal via CLI
- Using user-controlled `identity` directly in `format!("{}.db", identity)` allows path traversal
- Sanitize: keep only alphanumeric, `-`, `_` characters
- Use a fixed data directory: `~/.liberty/data/{safe_name}.db`
