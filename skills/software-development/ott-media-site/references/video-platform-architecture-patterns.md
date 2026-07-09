# Video Platform Architecture Patterns

Comparative analysis of video delivery architectures across major platforms, covering CDN, P2P, player tech, and federation models.

## Architecture Comparison

### hahatv4.com (누누티비-style) — Centralized CDN + P2P Plugin

```
사용자 → iframe → fvideostream → Clappr.js Player → Bunny CDN MP4
                                                        ↓
                                                   SwarmCloud P2P (WebRTC)
```

| Layer | Technology | Role |
|-------|-----------|------|
| Frontend | iframe embed | Page renders player in isolated frame |
| Player | **Clappr.js** v0.4.7 | Lightweight HTML5 player (~45KB gzip) |
| P2P | **CDNBye + SwarmCloud** (`@swarmcloud/media`) | WebRTC mesh network + ServiceWorker caching |
| Streaming | Direct MP4 (progressive download) | Single file, no adaptive bitrate |
| CDN | **Bunny CDN** (`*.b-cdn.net`) | Edge cache, $1/TB egress |
| Poster | `fvideostream.com/uploads/...` | Thumbnail before play |
| Premiere | N/A | Simple play/pause/fullscreen |

**Performance:** P2P handles ~70% of traffic, Bunny CDN handles the rest. First frame ~1-2s with CDN fallback.

### PeerTube — Federated + WebTorrent P2P

```
인스턴스 A → HLS (.m3u8 + .ts) → video.js → WebTorrent P2P
                                              ActivityPub → 인스턴스 B
                                                           → 인스턴스 C
```

| Layer | Technology | Role |
|-------|-----------|------|
| Player | **video.js** + hls.js | Custom PeerTube player |
| P2P | **WebTorrent** (BitTorrent over WebRTC) | .ts segment sharing between viewers |
| Streaming | **HLS** (adaptive bitrate) | Multiple resolutions (360p~4K) |
| Federation | **ActivityPub** | Cross-instance search, follow, mirror |
| CDN | Optional (Bunny, Cloudflare) | Configurable per instance |
| Storage | Local filesystem per instance | N/A |

**Key differentiators:** Decentralized federation (ActivityPub), HLS+ABR, open source (AGPLv3).

### DTube — Blockchain + IPFS + BitTorrent

```
크리에이터 → IPFS 저장 → WebTorrent P2P → video.js
                          ↑
                      Avalon Blockchain (보상/댓글)
```

| Layer | Technology | Role |
|-------|-----------|------|
| Player | **video.js** | Custom fork |
| P2P | **WebTorrent** | IPFS-backed BitTorrent streaming |
| Storage | **IPFS** | Decentralized content-addressed storage |
| Blockchain | **Avalon** (own chain) | DTC rewards, comments, voting |
| CDN | IPFS gateway (`d.tube`) | Fallback when P2P insufficient |
| Federation | None (centralized blockchain) | N/A |

**Pain points:** WebTorrent mobile support weak, IPFS gateways overloaded, first-frame latency 5-15s.

## P2P Technologies Comparison

| Feature | WebTorrent | SwarmCloud | CDNBye |
|---------|-----------|------------|--------|
| Protocol | BitTorrent over WebRTC | Custom WebRTC mesh | HLS.js P2P plugin |
| CDN fallback | ❌ No (P2P or bust) | ✅ Hybrid (P2P→CDN) | ✅ Hybrid |
| Browser support | Chrome/FF/Edge | All modern browsers | Chrome/FF/Edge |
| Mobile | Poor | Good (WebRTC native) | Good |
| ServiceWorker | ❌ | ✅ Cache across pages | ❌ |
| First frame (many peers) | 3-5s | <1s | 1-2s |
| First frame (few peers) | 5-15s | <2s (CDN fallback) | 2-3s |
| Setup complexity | Embed script | Single `<script>` tag | Plugin install |
| License | MIT | Apache 2.0 | MIT |

### When to use each

- **WebTorrent**: Pure P2P environments, desktop-focused audience, PeerTube federation
- **SwarmCloud**: Mixed traffic, mobile-heavy, CDN cost reduction (hahatv4.com model)
- **CDNBye**: Existing HLS pipeline, need quick P2P add-on

## Player Technology Comparison

| Feature | video.js | Clappr.js |
|---------|---------|-----------|
| Size (gzip) | ~120KB | ~45KB |
| Plugin ecosystem | Massive (hundreds) | Small but growing |
| Default UI | Basic (needs skin) | Polished built-in |
| Mobile touch | Manual config | Built-in optimized |
| HLS/DASH native | Plugin required | Plugin required |
| SwarmCloud P2P | Manual integration | Official plugin |
| Stats plugin | None built-in | Official plugin |
| Chromecast | Plugin | Official plugin |

**For decentralized/P2P platforms, Clappr.js advantages:**
- Lighter bundle (better for mobile)
- Native SwarmCloud/CDNBye plugin support
- StatsPlugin for usage metrics
- Better mobile touch experience

## CDN Fallback Chain Pattern

Multi-layer CDN architecture for resilience and cost reduction:

```
1순위: SwarmCloud P2P (WebRTC)    ← $0, peer-dependent
2순위: Caddy SSD Cache            ← SSD cost only
3순위: PeerTube instances (HTTP)  ← $0 (mutual hosting)
4순위: Bunny CDN                  ← $1/TB, global edge
5순위: IPFS 게이트웨이 직접       ← Slow, last resort
```

### Implementation (Caddy + Clappr.js)

```nginx
# Caddy — multi-layer CDN chain
cdn.example.com {
    # SwarmCloud P2P handled client-side by Clappr.js
    
    # PeerTube CDN fallback chain
    handle_path /webseed/* {
        @jp_available {
            header X-Cache "peertube-jp"
        }
        reverse_proxy https://jp.peertube.example.com:9000
        
        handle @jp_available not {
            reverse_proxy https://us.peertube.example.com:9000
        }
    }
    
    # Bunny CDN final fallback
    handle_path /cdn-fallback/* {
        reverse_proxy https://project.b-cdn.net
    }
}
```

```javascript
// Clappr.js — multi-source player
new Clappr.Player({
    sources: [
        {source: p2pBlobUrl, mimeType: "video/mp4"},           // 1st: P2P
        {source: cdnHttpUrl, mimeType: "video/mp4"},           // 2nd: CDN
    ],
    plugins: [
        LevelSelector,
        ClapprP2PPlugin  // SwarmCloud P2P
    ]
});
```

## PeerTube-as-CDN Architecture

Running multiple PeerTube instances as a distributed CDN mesh:

```
Origin PeerTube (Korea)
  ├── ActivityPub → PeerTube Japan (edge)
  │                   └── WebTorrent P2P
  ├── ActivityPub → PeerTube US (edge)
  │                   └── WebTorrent P2P
  └── Bunny CDN (final fallback)
```

**Pros:** Zero additional CDN cost, ActivityPub auto-sync, geo-distributed
**Cons:** Storage duplication (Nx), sync latency (minutes-hours), trust dependency

## Soketi (Pusher-compatible WebSocket Server)

Not a CDN — a **real-time messaging server** for WebSocket-based push notifications, chat, live updates.

- **Engine:** uWebSockets.js (C++ → Node.js, 10x faster than Socket.IO)
- **Protocol:** Pusher Protocol v7 — drop-in replacement
- **Scaling:** Redis Pub/Sub for multi-instance
- **Monitoring:** Prometheus metrics
- **Cost:** $5-10/month VPS vs Pusher $49/month for 500 connections

**Not suitable for:** video streaming, file delivery, or CDN purposes.

## Decision Matrix

| Use Case | Recommended Architecture |
|----------|------------------------|
| Traditional OTT (Netflix-style) | Bunny/Cloudflare CDN + HLS + video.js |
| Korean streaming site (누누티비 clone) | Bunny CDN + SwarmCloud P2P + Clappr.js |
| Decentralized video platform | IPFS + SwarmCloud P2P + Clappr.js + blockchain |
| Federation video platform | PeerTube + ActivityPub + WebTorrent |
| Live streaming | OwnCast/SRS + HLS + WebRTC |
