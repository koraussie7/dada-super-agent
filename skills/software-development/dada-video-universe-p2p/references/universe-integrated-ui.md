# Universe / DaTube Integrated Multi-Tab UI (index.html)

The DaTube platform at `dadatube.privseai.com` uses a single-page multi-tab HTML app that replaces the default React SPA. It combines video player, upload, and browsing in one page.

Branding: The logo shows "DaTube" (was "Universe" during earlier development).

## Architecture

```
Nav: [🎬 Universe] [📤 Upload link] [⚙️ Test link]
Tabs: [▶️ Player] [📤 Upload] [📂 Browse]
──────────────────────────────────────
Player Tab:
  ├── Engine bar: SwarmCloud P2P | Clappr+P2P | hls.js
  ├── Video player (with HLS P2P)
  ├── Seek controls (10s/1m/5m/10m + seek bar)
  ├── P2P stats (ratio, peers)
  ├── HLS video grid (7 videos, P2P-enabled)
  ├── MP4 video grid (18 videos, direct play)
  └── Debug log box

Upload Tab:
  ├── Drag-and-drop zone
  ├── Progress bar
  ├── Upload status
  └── Result links (MP4 URL + player link)

Browse Tab:
  └── Full video grid (all 25 videos)
```

## Implementation

File: `/var/www/universe/index.html`

### Engine Bar (4 modes)
```html
<button class="engine-btn" data-engine="swarmcloud">🌐 SwarmCloud <span>P2P</span></button>
<button class="engine-btn" data-engine="clappr">🎮 Clappr+P2P <span>P2P</span></button>
<button class="engine-btn" data-engine="hlsjs">⚡ hls.js</button>
```

### Player Engine Loading
The `loadVideo()` function selects the engine based on `curEngine`:
- **swarmcloud**: `P2PEngineHls` with `hlsjsInstance` binding + `onStats` for P2P ratio display
- **clappr**: `Clappr.Player` with `p2pConfig` in `hlsjsConfig`
- **hlsjs**: Plain `Hls()` with basic config (CDN-only, no P2P)

### Upload (inline in tab)
```javascript
async function uploadFile(f) {
  const fd = new FormData();
  fd.append('file', f);
  const xhr = new XMLHttpRequest();
  xhr.open('POST', '/upload-video', true);
  xhr.upload.onprogress = (e) => { /* progress bar */ };
  xhr.onload = () => {
    const r = JSON.parse(xhr.responseText);
    // Show MP4 URL + player link
  };
  xhr.send(fd);
}
```

### Tab Switching
```javascript
function switchTab(tab) {
  document.querySelectorAll('.tab-content').forEach(e => e.classList.remove('active'));
  document.getElementById('tab-'+tab).classList.add('active');
  document.querySelectorAll('.tabs button').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
}
```

### Video Grid
Each video card has an `onclick` that:
1. Highlights the card
2. Switches to the Player tab
3. Loads the video into the player

```javascript
card.onclick = () => {
  document.querySelectorAll('.video-card').forEach(c => c.classList.remove('active'));
  card.classList.add('active');
  document.querySelector('.tabs button[data-tab=player]').click();
  loadVideo(item);
};
```

### File Serving Order (Caddy)

The `index.html` replaces the React SPA at the root. Caddy serves files in this order:
1. Specific paths (`/hls/*`, `/s3/videos/*`, `/upload-video*`)
2. `upload.html` (standalone upload page)
3. `hls-test.html` (standalone test page)
4. `index.html` (integrated UI at `/`)
5. SPA fallback (rewrite to `/index.html` for any non-file path)

**⚠️ File permission pitfall**: `find /var/www/universe -type f -exec chmod 644 {} \\;` — new files created via write_file default to 600, Caddy returns 404.

## Differences from Standalone Pages

| Feature | `/index.html` (integrated) | `/hls-test.html` (standalone) | `/upload.html` (standalone) |
|---------|---------------------------|-------------------------------|-----------------------------|
| Player | ✅ | ✅ Full 4 engines + debug logs | ❌ |
| Upload | ✅ Inline | ❌ | ✅ Drag-drop |
| Browse | ✅ All videos | ✅ All videos | ❌ |
| Engine switch | 3 engines | 4 engines (+ Bundled) | ❌ |
| Debug logs | ✅ Compact | ✅ Detailed | ❌ |
| Nav | ✅ Integrated | ✅ Links to upload | ✅ Links to player/test |

## Pitfalls

- File permissions: `index.html` must be `644` (Caddy non-root user). `find /var/www/universe -type f -exec chmod 644 {} \;`
- The integrated UI uses `P2PEngineHls` from CDN (`cdn.jsdelivr.net/npm/@swarmcloud/hls`) — no npm dependency needed
- The `@swarmcloud/hls` CDN URL uses `p2p-engine.min.js` (NOT `swarmcloud-hls.min.js` which returns 404)
- For Clappr mode, `playerContainer` is replaced entirely with `<div id="clappr-player">` — re-setup is needed on engine switch
- All video data is hardcoded in HTML — update when new videos are added to `/data/universe-videos/`
