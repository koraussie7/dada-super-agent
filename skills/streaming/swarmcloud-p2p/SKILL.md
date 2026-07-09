---
name: swarmcloud-p2p
title: SwarmCloud P2P Integration
description: Integrate SwarmCloud P2P CDN with web video players (hls.js, Clappr). Covers script loading, token/zone config, and the deprecated plugin pitfalls.
domain: streaming
triggers:
  - swarmcloud
  - p2p
  - p2p-engine
  - clappr-p2p
  - p2p-cdn
  - swarm-p2p
---

# SwarmCloud P2P Integration

## Overview
SwarmCloud (formerly CDNBye) provides WebRTC-based P2P CDN for HLS video streaming.

## Script Loading Order (Critical)

```html
<!-- 1. P2P Engine FIRST (exposes P2PEngineHls) -->
<script src="//cdn.jsdelivr.net/npm/@swarmcloud/hls/p2p-engine.min.js"></script>
<!-- 2. Player library -->
<script src="//cdn.jsdelivr.net/npm/@clappr/player@0.11.16/dist/clappr.min.js"></script>
<!-- 3. hls.js standalone -->
<script src="https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/hls.min.js"></script>
```

- `clappr-p2p-plugin.min.js` is **deprecated** — do not use
- `hls.min.js` alone = plain hls.js (no P2P). `p2p-engine.min.js` = actual P2P engine.

## Clappr Integration

```javascript
var clappr = new Clappr.Player({ parentId: '#player', autoPlay: true, mute: true });
clappr.load({source: url});
setTimeout(function() {
    var pb = clappr.core && clappr.core.getCurrentPlayback();
    if (pb && pb._hls && typeof P2PEngineHls !== 'undefined') {
        var p2p = new P2PEngineHls({ trackerZone: 'us', token: 'TOKEN', useHttpRange: true });
        p2p.hlsjsInstance = pb._hls;
    }
}, 500);
si = setInterval(ut, 500); // time update for Clappr
```

### hls.js Standalone
```javascript
var p2p = new P2PEngineHls({ trackerZone: 'us', token: 'TOKEN' });
var hls = new Hls({ maxBufferLength: 20 });
p2p.hlsjsInstance = hls;
hls.loadSource(url);
hls.attachMedia(video);
```

## Token & Zone
- `token` — API token from SwarmCloud dashboard
- `trackerZone` — `'us'` / `'hk'` / `'eu'` — must match dashboard zone

## Domain Registration (Required)
1. https://dash.swarmcloud.net → select correct zone → login
2. Domain Management → add domain → verify (DNS TXT or file)

Without this: `"not registered at zone X"` warning, P2P won't work.

## Common Pitfalls

| Symptom | Cause | Fix |
|---|---|---|
| "Unable to play media" | `hls.min.js` not loaded | Add hls.js script |
| Deprecation warnings | Using `clappr-p2p-plugin` | Remove plugin, use native P2PEngineHls |
| "not registered at zone X" | Domain not in dashboard | Register domain |
| Clappr time 0:00/0:00 | No `setInterval` update | Add `si = setInterval(ut, 500)` |

## Verification
- Console: no JS errors
- No domain warning → P2P registered
- All 3 engines play: SwarmCloud P2P, Clappr+P2P, hls.js
