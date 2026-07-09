# Clappr.js Migration Guide: video.js → @clappr/player

Practical migration from video.js to Clappr.js in a Vue 3 + Vite project (Loops platform). Covers template changes, API differences, and Docker build pitfalls.

## Why Migrate

| Factor | video.js | @clappr/player |
|--------|---------|----------------|
| Bundle size (gzip) | ~120KB | ~45KB |
| Mobile touch | Manual config needed | Built-in optimized |
| SwarmCloud P2P | Manual integration | Native support |
| Vite integration | CSS import works | No separate CSS file |
| Plugin ecosystem | Massive | Small but focused |

## Step-by-Step Migration

### 1. Install @clappr/player

```bash
npm install @clappr/player
# Remove old video.js if no longer needed elsewhere
# npm uninstall video.js @types/video.js
```

**Check version:** Latest is `0.11.16` (as of June 2026). The package exports from `dist/clappr.js` as the main entry.

### 2. Update Package.json

Add to `dependencies`:
```json
"@clappr/player": "^0.9.0"
```

**🔴 Pitfall — Do NOT add to `package.json` manually without running `npm install`**:
If you manually edit `package.json` and rebuild the Docker image, `npm install` will install the new package. If you edit inside a running container, run `npm install` afterward.

**🔴 Pitfall — npm may prune other packages**:
When running `npm install @clappr/player` inside a running container (not during Docker build), npm may remove packages it considers unused. This can break the Vite build (e.g., `unplugin-auto-import` gets pruned). **Fix:** Run `npm install unplugin-auto-import@21.0.0` afterward, or rebuild the Docker image from scratch.

### 3. Update Imports

**Before (video.js):**
```javascript
import videojs from 'video.js'
import 'video.js/dist/video-js.css'
```

**After (Clappr):**
```javascript
import Clappr from '@clappr/player'
// ⚠️ No CSS import — @clappr/player v0.11.16 bundles styles internally.
// There is NO dist/clappr.min.css file in this version.
```

### 4. Update Template

**Before (video.js — uses `<video>` element):**
```html
<video
  ref="videoRef"
  class="video-js vjs-default-skin h-full w-full object-contain"
  playsinline
  :muted="isMuted"
></video>
```

**After (Clappr — uses `<div>` container):**
```html
<div
  ref="playerContainer"
  class="clappr-wrapper h-full w-full"
></div>
```

Clappr renders its own `<video>` element inside this container. You don't need a `<video>` element — the `<div>` is the mounting point.

### 5. Initialize Player

**Before (video.js):**
```javascript
const videoRef = ref(null)
let player = null

onMounted(async () => {
  await nextTick()
  
  // SwarmCloud P2P proxy
  let p2pUrl = props.videoUrl
  // ... P2P engine setup ...
  
  player = videojs(videoRef.value, {
    controls: false,
    autoplay: false,
    preload: 'auto',
    loop: true,
    fluid: true,
    muted: true,
    playbackRates: [0.5, 1, 1.5, 2],
    controlBar: { children: ['playToggle', 'volumePanel', 'progressControl', ...] }
  })
  
  player.on('ready', () => {
    playerReady.value = true
    player.src({ src: p2pUrl, type: 'video/mp4' })
  })
  
  player.on('loadedmetadata', () => {
    const videoElement = player.tech({ IWillNotUseThisInPlugins: true }).el()
    // get video dimensions
  })
  
  player.on('play', () => { isPaused.value = false })
  player.on('pause', () => { isPaused.value = true })
  player.on('error', (e) => { console.error('Video error:', e) })
})
```

**After (Clappr):**
```javascript
const playerContainer = ref(null)
let player = null

const setupClappr = (p2pUrl) => {
  if (!playerContainer.value) return
  
  player = new Clappr.Player({
    source: p2pUrl || props.videoUrl,
    parentId: playerContainer.value,  // DOM element, not selector string
    width: '100%',
    height: '100%',
    autoPlay: false,
    mute: true,
    loop: true,
    mediacontrol: {
      seekbar: '#FFF',
      buttons: '#FFF'
    }
  })
  
  player.on('ready', () => {
    playerReady.value = true
  })
  
  player.on('container:loadedmetadata', () => {
    const videoEl = player.el().querySelector('video')
    if (videoEl) {
      videoWidth.value = videoEl.videoWidth
      videoHeight.value = videoEl.videoHeight
    }
  })
  
  player.on('play', () => { isPaused.value = false })
  player.on('pause', () => { isPaused.value = true })
  player.on('error', (e) => { console.error('Clappr error:', e) })
}

onMounted(async () => {
  await nextTick()
  // ... P2P setup ...
  setupClappr(p2pUrl)
})
```

### 6. API Method Mappings

| video.js | Clappr.js | Notes |
|----------|-----------|-------|
| `player.play()` | `player.play()` | Same |
| `player.pause()` | `player.pause()` | Same |
| `player.paused()` | `player.isPlaying()` | Inverted — Clappr returns true when playing |
| `player.muted(true/false)` | `player.mute()` / `player.unmute()` | Separate methods, no boolean parameter |
| `player.src({ src: url, type: '...' })` | Set via `source` in constructor | Can't change source after init (use `destroy()` + recreate) |
| `player.dispose()` | `player.destroy()` | Same purpose |
| `player.one('ready', fn)` | `player.once('ready', fn)` | Slightly different method name |
| `player.load()` | Not needed | Clappr loads automatically |
| `player.readyState()` | Not available | Check via `player.isPlaying()` instead |
| `videoEl.videoWidth/videoHeight` | `player.el().querySelector('video').videoWidth` | Deeper DOM access needed |

### 7. Pause/Play Logic

**Before (video.js — checks paused state):**
```javascript
if (player && !player.paused()) {
    pause()
} else {
    await play()
}
```

**After (Clappr — uses isPlaying):**
```javascript
if (player && !player.isPlaying()) {
    await play()
} else {
    pause()
}
```

### 8. Mute Toggle

**Before:**
```javascript
player.muted(true)   // mute
player.muted(false)  // unmute
```

**After:**
```javascript
player.mute()     // mute
player.unmute()   // unmute
```

**🔴 Pitfall:** Clappr's `mute()` method takes no arguments. `player.mute(false)` does NOT unmute.

### 9. Cleanup (onUnmounted)

**Before:**
```javascript
if (player) {
    player.dispose()
    player = null
}
```

**After:**
```javascript
if (player) {
    player.destroy()
    player = null
}
```

## CSS: Inline Styles vs External

With Clappr, you don't need `video-js.css`. The player renders its own controls with built-in styles. For custom styling, use Vue scoped CSS or deep selectors:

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

## Preloading

Clappr handles preloading internally — no `player.load()` call needed. The `preload` parameter can be omitted. If you need to force-load before playback, simply instantiate the player earlier (the `source` is set during construction).

## Keeping SwarmCloud P2P

The SwarmCloud `P2PEngineMedia` integration stays the same — it's independent of the player:

```javascript
// Unchanged — works with both video.js and Clappr
let p2pUrl = props.videoUrl
try {
    const engine = new P2PEngineMedia({
        // token: '...', // Register at https://oms.cdnbye.com for production
    })
    const proxied = await engine.getProxiedUrl(props.videoUrl)
    if (proxied) p2pUrl = proxied
} catch (e) {
    console.warn('SwarmCloud P2P init failed, using direct URL:', e)
}
```

The only change is that `p2pUrl` is now passed to Clappr's `source` option instead of `player.src()`.

## Docker Build Considerations

### Pitfall: Build Cache and npm Pruning

When changing npm dependencies in a Docker build:
1. The Docker build uses a fresh `npm install` — no packages are "uninstalled"
2. But npm may use a cached `package-lock.json` from a previous build
3. **Fix:** Use `--no-cache-filter=stage-1` or clear the Docker build cache:
   ```bash
   docker builder prune --filter type=exec.cachemount
   ```

### Pitfall: Running `npm install` inside a Running Container

If you install packages inside a running container (not during Docker build):
- npm may **prune** packages that were previously installed by a different `package-lock.json`
- This removes critical build tools like `unplugin-auto-import`, `vite`, etc.
- **Fix:** Always rebuild the Docker image for production. For quick tests, reinstall missing packages.

### CSS Import Path Does Not Exist

`@clappr/player` v0.11.16 does **NOT** include a CSS file at `dist/clappr.min.css`. Do NOT add:
```javascript
// ❌ Will fail the Vite build
import '@clappr/player/dist/clappr.min.css'
```

The player bundles its styles internally. No external CSS import needed.

## Verification Checklist

- [ ] Page loads without JS console errors related to Clappr
- [ ] Video plays on click (play/pause toggle works)
- [ ] Mute/unmute button works
- [ ] Video orientation detected correctly (loadedmetadata)
- [ ] Loop works (video restarts from beginning)
- [ ] Sensitive content overlay shows/hides correctly
- [ ] Comments panel still works
- [ ] Like/bookmark/share buttons functional
- [ ] Mobile touch interactions work (long-press pause, tap play/pause)
- [ ] SwarmCloud P2P CDN still active (check `sw.js` is registered)
- [ ] Docker image builds successfully (no CSS import error)
- [ ] Browser devtools shows `Clappr` player instance attached to the DOM
