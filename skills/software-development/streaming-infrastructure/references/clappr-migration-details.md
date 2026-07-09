# Clappr.js Migration from video.js (Vue Component)

## Package

```
npm install @clappr/player
npm uninstall clappr  # old deprecated package
```

## Template Changes

**Before (video.js):**
```html
<video ref="videoRef" class="video-js vjs-default-skin h-full w-full object-contain"
  playsinline :muted="isMuted" fetchpriority="high"></video>
```

**After (Clappr):**
```html
<div ref="playerContainer" class="clappr-wrapper h-full w-full"></div>
```

## Script Changes

| video.js | Clappr.js |
|----------|-----------|
| `import videojs from 'video.js'` | `import Clappr from '@clappr/player'` |
| `import 'video.js/dist/video-js.css'` | `import '@clappr/player/dist/clappr.min.css'` |
| `player = videojs(videoRef.value, {...})` | `player = new Clappr.Player({source, parentId: playerContainer.value, ...})` |
| `player.muted(true)` | `player.mute()` |
| `player.muted(false)` | `player.unmute()` |
| `!player.paused()` | `player.isPlaying()` |
| `player.dispose()` | `player.destroy()` |
| `player.on('ready', ...)` | Same |
| `player.on('play', ...)` | Same |
| `player.on('pause', ...)` | Same |
| `player.on('error', ...)` | Same |
| `player.on('loadedmetadata', ...)` | `player.on('container:loadedmetadata', ...)` |
| `player.readyState()` | Not available (Clappr handles preloading) |
| `player.load()` | Not needed (Clappr loads on init) |
| `player.one('ready', resolve)` | Not needed (Clappr fires `ready` once) |
| `player.src({src: url, type: 'video/mp4'})` | Set via `source` in Player constructor or `player.load(source)` |

## Clappr Player Constructor Options

```javascript
player = new Clappr.Player({
    source: videoUrl,           // String URL
    parentId: containerElement, // DOM element
    width: '100%',
    height: '100%',
    autoPlay: false,            // Don't autoplay on init
    mute: true,                 // Start muted
    loop: true,                 // Loop video
    mediacontrol: {
        seekbar: '#FFF',        // Seekbar color
        buttons: '#FFF'         // Button color
    }
})
```

## Getting Video Dimensions

After `container:loadedmetadata` event:

```javascript
player.on('container:loadedmetadata', () => {
    const videoEl = player.el().querySelector('video')
    if (videoEl) {
        const w = videoEl.videoWidth
        const h = videoEl.videoHeight
        const aspect = w / h
        if (aspect < 0.95) orientation = 'portrait'
        else if (aspect > 1.05) orientation = 'landscape'
        else orientation = 'square'
    }
})
```

## CSS for Clappr in TikTok-style Layout

```css
.clappr-wrapper {
    position: relative;
    width: 100%;
    height: 100%;
}
.clappr-wrapper :deep(.clappr-player) {
    width: 100% !important;
    height: 100% !important;
}
.clappr-wrapper :deep(.media-control) {
    background: linear-gradient(to top, rgba(0,0,0,0.5) 0%, transparent 50%);
}
```

## SwarmCloud P2P + Clappr

The P2PEngineMedia integration works identically with Clappr:

```javascript
const engine = new P2PEngineMedia({})
const proxied = await engine.getProxiedUrl(videoUrl)
player = new Clappr.Player({
    source: proxied || videoUrl,
    parentId: playerContainer.value,
    ...
})
```

## Common Issues

1. **`clappr` package not `@clappr/player`**: The old `clappr` package (0.3.13) is deprecated. Use `@clappr/player` instead.
2. **Container permissions**: When running `npm install` in a Docker container, run as root (`docker exec -u root`) to avoid EACCES errors. If npm removed critical devDependencies during install, rerun `npm install` to restore them.
