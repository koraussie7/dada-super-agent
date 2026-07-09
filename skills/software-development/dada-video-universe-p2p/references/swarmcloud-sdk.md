# SwarmCloud SDK (@swarmcloud/hls) v2.18 Reference

## Package Structure (from npm tarball)
| File | Size | Purpose |
|---|---|---|
| `p2p-engine.min.js` | 208KB | **Main** — `P2PEngineHls` global, both hls.js + SW engines |
| `hls.min.js` | ~250KB | **Bundled** — hls.js + P2PEngineHls built-in, exports `SwarmCloudHls.{Hls, P2PEngineHls}` |
| `hls.light.min.js` | ~180KB | Light version (no subtitles/alternate-audio) |
| `hlsjs-p2p-engine.min.js` | ~120KB | hls.js-only P2P engine (lighter) |
| `sw-p2p-engine.min.js` | ~80KB | ServiceWorker-only engine |
| `clappr-p2p-plugin.min.js` | ~30KB | Clappr plugin (`SwarmCloudClapprPlugin` / `CDNByeClapprPlugin`) |
| `hls-proxy.js` | — | HLS proxy helper |
| `p2p-engine.es.min.js` | — | ES module version |

## Browser Support
- Chrome 67+, Firefox 68+, Safari 13+, Edge 79+
- iOS Safari: uses ServiceWorker engine fallback (MSE unsupported)
- P2PEngineHls.isSupported() → check before init

## P2PEngineHls Config
```js
{
  swarmId: string,           // REQUIRED: unique per video content
  token: string,             // REQUIRED for production (SwarmCloud dashboard)
  debug: boolean,            // false in production
  live: boolean,             // false for VOD
  startFromSegmentOffset: number,  // 2 (earlier = faster P2P)
  useHttpRange: boolean,     // true (hybrid CDN+P2P)
  prefetchOnly: boolean,     // false
  maxConcurrentDownloads: number, // 4-8, default 6
  maxBufferSize: number,     // bytes, default 60MB
  hlsjsInstance: Hls|null,   // attach existing hls.js
  onStats: function,         // stats callback
}
```

## Stats Object
```json
{
  "peers": 3,
  "p2p": 52428800,     // bytes served via P2P
  "cdn": 157286400,    // bytes served via CDN
  "ratio": 0.25        // p2p / (p2p + cdn)
}
```

## Clappr Plugin Usage
```js
new Clappr.Player({
  playback: {
    playbacks: { hls: window.SwarmCloudClapprPlugin },  // register plugin
    hlsjsConfig: {
      p2pConfig: {
        // P2PEngineHls config goes here for Clappr
        debug: true,
        startFromSegmentOffset: 2,
      }
    }
  }
})
```
Note: The Clappr plugin is deprecated but still works. Recommended path: use `P2PEngineHls` directly with `hlsjsInstance` binding.

## Performance Optimization (from SwarmCloud docs)
- **Segment duration**: 3-4s ideal (too short = P2P overhead, too long = peer match rate ↓)
- **Multi-bitrate (ABR)**: Avoid or keep to 2-3 ladders max (peer match rate suffers)
- **fMP4 vs MPEG-TS**: MPEG-TS for best compatibility, fMP4 for modern browsers
- **GOP alignment**: Must match segment boundary exactly (hence -g 48 for 24fps * 4s)
- **Expected P2P ratio**: 50-80% with good tuning, 40-70% CDN cost reduction
