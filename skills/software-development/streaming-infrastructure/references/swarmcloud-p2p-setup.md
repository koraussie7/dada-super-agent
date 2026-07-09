# SwarmCloud P2P CDN Setup — Correct Integration Guide

**⚠️ 2026 Update:** This skill was originally written for `@swarmcloud/media` (deprecated). The current SDK is **`@swarmcloud/hls` v2.18** with `P2PEngineHls`. Key differences:
- OLD: `@swarmcloud/media` with `P2PEngineMedia.getProxiedUrl()` — proxied URL approach
- NEW: `@swarmcloud/hls` with `P2PEngineHls` — wraps native hls.js with P2P (higher performance, better browser support)

## Overview

Two integration approaches for P2P HLS video streaming with SwarmCloud:

| Approach | SDK | Use Case |
|----------|-----|----------|
| **P2PEngineHls** | `@swarmcloud/hls` — `p2p-engine.min.js` | hls.js-based players (best performance, iOS Safari support) |
| **Bundled** | `@swarmcloud/hls` — `hls.min.js` | Standalone player with hls.js built in |
| **Clappr Plugin** | `clappr-p2p-plugin.min.js` | Clappr.js players with P2P |
| **Service Worker** | `sw-p2p-engine.min.js` | Transparent proxy for all media requests |

## CDN URLs (correct)

The SDK is `@swarmcloud/hls` (NOT `swarmcloud-hls` on npm). Correct CDN URLs:

| File | CDN URL | Size |
|------|---------|------|
| p2p-engine.min.js | `https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/p2p-engine.min.js` | 208KB |
| hls.min.js (bundled) | `https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/hls.min.js` | ~300KB |
| hls.light.min.js | `https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/hls.light.min.js` | ~200KB |
| hlsjs-p2p-engine.min.js | `https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/hlsjs-p2p-engine.min.js` | ~150KB |
| sw-p2p-engine.min.js | `https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/sw-p2p-engine.min.js` | ~150KB |
| clappr-p2p-plugin.min.js | `https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/clappr-p2p-plugin.min.js` | ~50KB |
| p2p-engine.es.min.js | `https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/p2p-engine.es.min.js` | ES module version |

**⚠️ Wrong URL (404):** `https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/dist/swarmcloud-hls.min.js` — the file is NOT in a `dist/` subdirectory.

## P2PEngineHls API (Correct Pattern)

### CDN Script Load

```html
<script src="https://cdn.jsdelivr.net/npm/hls.js@latest"></script>
<script src="https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/p2p-engine.min.js"></script>
```

### JavaScript Init

```javascript
// Check support
if (typeof P2PEngineHls !== 'undefined' && P2PEngineHls.isSupported()) {
  // Create P2P engine (before hls.js)
  const p2pEngine = new P2PEngineHls({
    // token: 'YOUR_TOKEN',  // SwarmCloud dashboard token
    debug: true,
    // P2P optimization
    startFromSegmentOffset: 2,   // Start P2P from segment 2
    useHttpRange: true,          // HTTP Range Request hybrid mode
    maxConcurrentDownloads: 6,
    maxBufferSize: 60 * 1024 * 1024,
    onStats: (stats) => {
      console.log(`P2P: ${stats.peers} peers, ${(stats.p2p/(stats.p2p+stats.cdn)*100).toFixed(1)}% p2p`);
    }
  });

  // Create hls.js instance
  const hls = new Hls({
    maxBufferLength: 20,
    maxMaxBufferLength: 40,
    enableWorker: true,
  });

  // BIND: attach P2P engine to hls.js
  p2pEngine.hlsjsInstance = hls;

  // Load HLS source
  hls.loadSource('/path/to/playlist.m3u8');
  hls.attachMedia(videoElement);
}
```

### Meteor Integration Pattern (p2p-manager.js)

```javascript
import P2PEngineHls from '@swarmcloud/hls'

const P2PManager = {
  engine: null,
  hls: null,
  currentSwarmId: null,
  enabled: false,

  init(videoId, sourceUrl, opts = {}) {
    const token = Meteor.settings?.public?.swarmcloudToken
    if (!token) { this.enabled = false; return false }

    this.currentSwarmId = `dada-video-${videoId}`
    this.engine = new P2PEngineHls({
      swarmId: this.currentSwarmId, token,
      startFromSegmentOffset: 2, useHttpRange: true,
      ...opts,
    })
    this.enabled = true
    return true
  },

  attachToHls(hlsInstance) {
    if (this.engine && hlsInstance) {
      this.engine.hlsjsInstance = hlsInstance
    }
  },

  getStats() {
    if (this.engine?.getStats) return this.engine.getStats()
    return { p2p: 0, cdn: 0, peers: 0 }
  },

  cleanup() {
    if (this.engine) try { this.engine.destroy() } catch(e) {}
    this.engine = null; this.hls = null; this.enabled = false
  }
}
```

## Clappr.js + SwarmCloud P2P (Official Demo Pattern — No Deprecated Plugin)

**⚠️ DO NOT use `clappr-p2p-plugin.min.js` — it is deprecated.** The official SwarmCloud demo at `https://github.com/swarm-cloud/hls-p2p-engine/blob/main/demo/clappr.html` uses `P2PEngineHls` directly with a simpler pattern.

### Script Loading Order (Verified Working June 2026)

```html
<!-- 1. P2P engine (MUST be first — exposes P2PEngineHls global) -->
<script src="//cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/p2p-engine.min.js"></script>
<!-- 2. hls.js (standalone — P2P engine does NOT expose Hls global) -->
<script src="//cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/hls.min.js"></script>
<!-- 3. Clappr player (use pinned version from official demo) -->
<script src="//cdn.jsdelivr.net/npm/@clappr/player@0.11.16/dist/clappr.min.js"></script>
```

**⚠️ Critical:** Both `p2p-engine.min.js` AND `hls.min.js` from `@swarmcloud/hls` must be loaded. `p2p-engine.min.js` exposes `P2PEngineHls` but does NOT expose `Hls` as a global. Without `hls.min.js`, the `new Hls({...})` pattern used by `_swarm()` and Clappr's internal playback will fail with `"Hls is undefined"`.

### Integration Pattern (Official Demo + Production Adjustments)

```javascript
function initClapprWithP2P(url, playerContainerId = '#clappr-player') {
  const player = new Clappr.Player({
    parentId: playerContainerId,
    autoPlay: true,
  });

  // Load source AFTER creating player (so we can access internal hls.js)
  player.load({ source: url });

  // ⚠️ Production requirement: use setTimeout to let Clappr create its internal
  // playback before accessing player.core.getCurrentPlayback(). The official
  // demo does this synchronously, but in practice (verified June 2026 on
  // @clappr/player@0.11.16), the playback may not be ready immediately.
  // A 500ms delay is safe. Without it, playback._hls may be null and P2P
  // binding silently fails.
  setTimeout(() => {
    try {
      const playback = player.core && player.core.getCurrentPlayback();
      if (playback && playback._hls && typeof P2PEngineHls !== 'undefined') {
        const p2pConfig = {
          trackerZone: 'us',
          token: 'YOUR_TOKEN',  // From SwarmCloud dashboard
          useHttpRange: true,
          startFromSegmentOffset: 2,
        };
        const engine = new P2PEngineHls(p2pConfig);
        engine.hlsjsInstance = playback._hls;
        // Store reference for cleanup
        window.__clapprP2p = engine;
        console.log('P2P attached to Clappr');
      }
    } catch(e) {
      console.warn('P2P attachment error:', e.message);
    }
  }, 500);

  player.on(Clappr.Events.PLAYER_PLAY, () => console.log('Clappr playing'));
  player.on(Clappr.Events.PLAYER_ERROR, (e) => console.error('Clappr error:', e));
}
```

**Key differences from previous documented pattern (corrected June 2026):**
- ❌ No `tryRegisterServiceWorker()` needed — the official demo does NOT call it
- ⚠️ **`setTimeout(500ms)` IS needed in production** — despite the official demo accessing `player.core.getCurrentPlayback()` synchronously, real testing shows the playback object isn't always ready immediately after `player.load()`. Without the delay, `playback._hls` is null and P2P silently fails.
- ✅ `player.load({source: url})` AFTER constructor — NOT `source:` in constructor
- ✅ Use `//cdn.jsdelivr.net/npm/@clappr/player@0.11.16/dist/clappr.min.js` (pinned version from official demo)

### Domain Registration (Step-by-Step)

When P2P fails with `"<domain> not registered at zone <zone>, p2p not working now!"`, the serving domain must be registered in the [SwarmCloud Dashboard](https://dash.swarmcloud.net). Every time you change the serving domain (e.g., rename from `universe.example.com` to `dadatube.example.com`), re-registration is required.

### Steps

1. **Select the correct zone** — The dashboard defaults to Europe. If your account/TLD was created for US zone, select **USA** from the zone dropdown at login.
   - Dashboard URLs: `dash.swarmcloud.net` (Europe/US switchable), `dashboard.swarmcloud.net`, `dash.meshify.cloud`
   - Each zone has its own domain list — a domain registered in US zone won't appear in Europe zone dashboard and vice versa

2. **Log in** with your account email + password

3. **Go to Website Management** (left sidebar menu)

4. **Click "Register Your Domain/Root Domain"** button

5. **Fill in:**
   - `Domain`: your full domain (e.g., `dadatube.example.com`)
   - `Play URL`: a sample HLS `.m3u8` URL from your server (used for verification — e.g., `https://dadatube.example.com/hls/playlist.m3u8`)

6. **Domain validation** — SwarmCloud offers two methods:
   - **DNS TXT record**: Add a TXT record to your domain
   - **File upload**: Place a verification file at a specific URL path

7. **Copy the token** from the dashboard to your SDK config (e.g., `token: 'sIetAhxvg'`)

### Root Domain Coverage

The docs say: *"You can use root domain to match all sub-domains"*. If `example.com` is registered, all subdomains like `video.example.com` are implicitly covered. However, the SDK warning may still appear for new/changed subdomains until the subdomain itself is added as a separate entry.

### Known Issue: Zone Mismatch (June 2026)

Even after correctly registering the domain under **US** zone in the dashboard and setting `trackerZone: 'us'` in the SDK config, the SDK persists in logging:
```
<domain> not registered at zone Europe, p2p not working now!
```

This happens because:
- The SDK's default tracker connection is to the **European** cluster (`cgi-eu.swarmcloud.net`)
- The `trackerZone: 'us'` config option is **not being honored** by `@swarmcloud/hls@2.18.0` in the web SDK
- The dashboard API calls correctly go to `cgi-us.swarmcloud.net/v1/...` (confirmed via network tab), but the P2P SDK doesn't follow the same zone

**Impact:** P2P degrades to CDN-only mode (normal video playback, no P2P acceleration). This is a P2P optimization issue, not a playback-blocking error.

**Workarounds attempted:**
| Approach | Result |
|----------|--------|
| `trackerZone: 'us'` in P2PEngineHls constructor | ❌ Still connects to Europe |
| `trackerZone: 'us'` + `token` together | ❌ Same result |
| `trackerZone` + `live: false` (VOD mode) | ❌ Same |
| Pinning `@swarmcloud/hls@2.14.3` (older stable) | ❌ Broke autoplay entirely |
| Registering subdomain specifically (not relying on root domain) | ❌ Warning persists |

**Root cause hypothesis:** The `p2p-engine.min.js` SDK's default tracker zone is hardcoded or environment-detected, and the `trackerZone` config option is either ignored or deprecated in v2.18.

**If P2P is critical:** Contact SwarmCloud support (`service@cdnbye.com` / Telegram `@cdnbye`) for the correct zone configuration for v2.18. The domain itself IS registered and Active in the dashboard — the issue is purely the SDK connecting to the wrong tracker endpoint.

## Production Token Setup

```javascript
const p2pConfig = {
  trackerZone: 'us',          // Use 'us' for USA/Asia, 'eu' for Europe
  token: 'sIetAhxvg',         // From SwarmCloud dashboard
  useHttpRange: true,
  startFromSegmentOffset: 2,
};
```

### UI Time Updates (setInterval Required)

Clappr's internal `<video>` element does NOT fire native `timeupdate` events that bind via `v.addEventListener('timeupdate', handler)`. The time must be polled:

```javascript
// Start polling immediately after player creation
const timeInterval = setInterval(() => {
  const current = player.getCurrentTime();  // Clappr API
  const duration = player.getDuration();
  // Update DOM elements with fmt(current) + fmt(duration)
  document.getElementById('currentTime').textContent = fmt(current);
  document.getElementById('duration').textContent = fmt(duration);
}, 500);

// Cleanup on destroy
player.on(Clappr.Events.PLAYER_STOP, () => clearInterval(timeInterval));
```

**Without `setInterval(ut, 500)`, the time display will stay at `0:00 / 0:00` even though the video is playing.**

### Why This Works

| Component | Role |
|-----------|------|
| `player.load({source})` | Loads HLS source into Clappr, creating internal hls.js playback synchronously |
| `player.core.getCurrentPlayback()._hls` | Gets the internal hls.js instance Clappr creates for HLS playback |
| `engine.hlsjsInstance = playback._hls` | Tells P2PEngineHls to intercept segment requests from Clappr's hls.js |
| `setInterval(ut, 500)` | Polls Clappr for current time (Clappr video elements don't fire native timeupdate) |

### Cleanup

```javascript
function destroyClapprPlayer() {
  if (window.__clapprP2p) {
    try { window.__clapprP2p.destroy(); } catch(e) {}
    window.__clapprP2p = null;
  }
  if (window.__clapprTimeInterval) {
    clearInterval(window.__clapprTimeInterval);
  }
  if (player) {
    try { player.destroy(); } catch(e) {}
    player = null;
  }
}
```

### Key Differences from Deprecated Plugin

| Aspect | Old Plugin (`clappr-p2p-plugin.min.js`) | Official Demo Pattern (`P2PEngineHls` direct) |
|--------|---------|---------|
| Scripts | 4 scripts (hls.js + p2p-engine + clappr + clappr-p2p-plugin) | 3 scripts (p2p-engine + hls.min.js + clappr) |
| Clappr config | `playbacks: {hls: window.SwarmCloudClapprPlugin}` + `p2pConfig` in hlsjsConfig | No special config — P2P attached after playback creation |
| P2P binding | Auto-detected by plugin | Manual: `engine.hlsjsInstance = playback._hls` |
| Error `"Please put p2p-engine script before this script"` | Common timing issue | ✅ Never occurs |
| Time updates | Works automatically | **Needs `setInterval(ut, 500)`** — Clappr's internal video element doesn't fire native timeupdate |
| Domain registration | Required at SwarmCloud dashboard | Required at SwarmCloud dashboard (same) |
| Future-proof | ❌ Deprecated, will be removed | ✅ Current recommended API |

## FFmpeg HLS Optimization for P2P

### 4-Second Segments (Critical for P2P Ratio)

SwarmCloud P2P works best with **3-4 second segments**. Longer segments (10s) reduce P2P peer matching probability.

```bash
ffmpeg -i input.mp4 \
  -c:v libx264 -preset veryfast -crf 23 \
  -g 48 \                              # 4s × 12fps = 48 frames
  -keyint_min 48 \
  -sc_threshold 0 \                    # No scene-change keyframes
  -force_key_frames "expr:gte(t,n_forced*4)" \  # Exact 4s keyframes
  -c:a aac -b:a 128k -ar 48000 \
  -f hls \
  -hls_time 4 \                         # ★ 4s segments
  -hls_playlist_type vod \
  -hls_list_size 0 \
  -hls_flags independent_segments \
  -hls_segment_type mpegts \            # .ts for max compat; or fmp4
  -hls_segment_filename "seg_%03d.ts" \
  output.m3u8
```

### Multi-bitrate (Optional)

If needed, use 2-3 renditions max (more reduces P2P matching):

```bash
ffmpeg -i input.mp4 \
  -filter_complex "[0:v]split=3[v1][v2][v3];[v1]scale=1280:720[v1out];[v2]scale=854:480[v2out];[v3]scale=640:360[v3out]" \
  -map "[v1out]" -b:v:0 2800k \
  -map "[v2out]" -b:v:1 1400k \
  -map "[v3out]" -b:v:2 800k \
  -c:v libx264 -preset veryfast -crf 23 \
  -g 48 -keyint_min 48 -sc_threshold 0 \
  -force_key_frames "expr:gte(t,n_forced*4)" \
  -c:a aac -b:a 128k \
  -f hls -hls_time 4 -hls_playlist_type vod \
  -hls_segment_type mpegts \
  -master_pl_name master.m3u8 \
  -var_stream_map "v:0,a:0,name:720p v:1,a:0,name:480p v:2,a:0,name:360p" \
  "v%v/playlist.m3u8"
```

### Keyframe Verification

```bash
# Check keyframe interval
ffprobe -v quiet -select_streams v:0 -show_entries frame=key_frame,pkt_pts_time -of csv=p=0 output.ts | grep "^1" | head -5
```

### Comparison: 10s vs 4s

| Metric | 10s segments | 4s segments (P2P optimized) |
|--------|:-----------:|:--------------------------:|
| Seek granularity | 10s min skip | **4s min skip** |
| P2P peer matching | Low (fewer peers share same segment) | **~2.5x more matches** |
| Total segments | 1x | **2.5x** |
| Storage overhead | ~5% | **~8%** |
| Transcode time | 1x | **1.05x** (negligible) |
| HLS playlist size | Smaller | **2.5x** |

## Pitfalls

- **⚠️ Domain registration required — P2P won't work on new/changed domains:** When P2P fails with `"<domain> not registered at zone Europe, p2p not working now!"`, the domain must be registered in the [SwarmCloud Dashboard](https://www.swarmcloud.net). This happens when you change the serving domain (e.g., rename from `universe.example.com` to `dadatube.example.com`). Until registered, the P2P engine falls back to CDN-only mode silently. The video will play, but without P2P acceleration. Fix: go to SwarmCloud Dashboard → Domains → Add new domain.
- **⚠️ npm package name conflict:** `npm install swarmcloud` installs a **Hypercore gallery desktop app** (v1.0.2), NOT the P2P CDN SDK. The correct npm package for the P2P SDK is **`@swarmcloud/hls`**.
- **⚠️ Token required for production:** Without a SwarmCloud token, P2P may work in local/dev mode but not scale. Register at https://www.swarmcloud.net/ for a free trial token.
- **⚠️ `clappr-p2p-plugin.min.js` is deprecated** — Do not use. The correct pattern is documented in the Clappr section above.
- **⚠️ Both `p2p-engine.min.js` AND `hls.min.js` required:** `p2p-engine.min.js` exposes `P2PEngineHls` but does NOT expose `Hls` global. Code using `new Hls()` will fail without hls.min.js.
- **CORS required:** All `.ts` and `.m3u8` endpoints need `Access-Control-Allow-Origin: *` for WebRTC P2P data channels (cross-origin peer connections).
- **iOS Safari:** ServiceWorker engine is used automatically as fallback (WebRTC DataChannel not available). Test on actual iOS devices.
- **Multi-bitrate reduces P2P efficiency:** Each bitrate variant creates a separate swarm. Fewer peers per swarm = lower P2P ratio. Use single bitrate or max 2-3 renditions.

## Test Page

A comprehensive test page is at `templates/hls-p2p-test.html` in this skill directory. Deploy to any web root:

```bash
# Deploy to universe server
cp /root/.hermes/skills/software-development/streaming-infrastructure/templates/hls-p2p-test.html /var/www/universe/hls-test.html
```

The test page includes 4 engine modes: SwarmCloud P2P, Clappr+P2P, SwarmCloud Bundled, and plain hls.js.
