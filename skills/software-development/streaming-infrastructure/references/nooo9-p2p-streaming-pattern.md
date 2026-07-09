# nooo9.tv / fvideostream / hahatv4 Streaming Pattern

## Architecture

```
Site (PHP/GNUBOARD5 — nooo9.tv, hahatv4.com, etc.)
  └─ iframe → fvideostream.com/stream/getPlayer/{id}
       └─ Clappr.Player (v0.4.7, HTML5 player)
            ├─ Source: MP4 direct from BunnyCDN (see domain patterns below)
            ├─ Poster: fvideostream.com/uploads/movie/{id}/thumbnail/{hash}.jpg
            ├─ P2P: CDNbye (cdnbye hlsjs-p2p-engine) — WebRTC datachannel
            ├─ P2P: @swarmcloud/media — secondary P2P engine
            ├─ Plugin: LevelSelector (quality switching — but only 1 MP4)
            ├─ Plugin: Chromecast (clappr-chromecast-plugin)
            ├─ Plugin: Stats (@clappr/stats-plugin — usage analytics)
            └─ Subtitles: Japanese track (soft subs, `kind: 'subtitles'`)
```

## Key Components

### Player: Clappr (v0.4.7)
- Open-source HTML5 media player (clappr.io)
- Loaded from `//cdn.jsdelivr.net/npm/@clappr/player@0.4.7/dist/clappr.min.js`
- Extensible via plugins (LevelSelector, Chromecast, Stats)
- Player initialization code pattern:
  ```javascript
  var player = new Clappr.Player({
      sources: [
          {source: mp4_url, mimeType: "video/mp4"},
      ],
      playback: {
          crossOrigin: 'anonymous',
          externalTracks: [{
              lang: 'ja',
              label: 'Japanese',
              src: '',
              kind: 'subtitles'
          }],
      },
      poster: '/uploads/movie/{id}/thumbnail/{hash}.jpg',
      autoPlay: false,
      width: '100%',
      height: '100%',
      preload: 'auto',
      plugins: [LevelSelector],
      events: { onPlay: initialize_text_tracks }
  });
  player.attachTo(document.getElementById('player-wrapper'));
  ```

### BunnyCDN Domain Patterns

Two domain patterns appear across sites:

| Pattern | Example | Notes |
|---------|---------|-------|
| **Custom domain** | `s06.zen119.com` → BunnyCDN | Gets **suspended frequently** (DMCA); response: "BunnyCDN Node DE1-1080 — Domain suspended or not configured" |
| **b-cdn.net subdomain** | `noonoo-e128.b-cdn.net` | BunnyCDN's own domain — **more stable** but pattern is identifiable: `{site}-e{edge}.b-cdn.net` (e.g. e128 = edge server 128) |

### P2P: CDNbye + SwarmCloud (dual setup)

Two P2P engines loaded simultaneously via separate CDN scripts:
1. **CDNbye** (`cdnbye` package at `//cdn.jsdelivr.net/npm/cdnbye@latest/dist/hlsjs-p2p-engine.min.js`)
2. **@swarmcloud/media** (`//cdn.jsdelivr.net/npm/@swarmcloud/media`)

Both use WebRTC to share video segments between viewers, reducing BunnyCDN bandwidth costs.

### Custom Banner Plugin (Ad Overlay)

The Clappr player includes a custom `Banner` plugin that:
- Shows an image ad overlay in the bottom-right corner of the player
- Auto-hides after **20 seconds** (`setTimeout(..., 20000)`)
- On fullscreen toggle: calls `alert('ad')` (intrusive ad prompt)
- Links to `this.options.banner.link_url` in a new tab

```javascript
var Banner = Clappr.UIContainerPlugin.extend({
    name: 'banner',
    bindEvents: function () {
        this.listenTo(this.container, Clappr.Events.CONTAINER_READY, this.onReady)
        this.listenTo(this.container, Clappr.Events.PLAYER_FULLSCREEN, this.onFullscreen);
    },
    onReady: function() {
        // Creates <a><img></a> overlay, auto-hides after 20s
    },
    onFullscreen: function(f) {
        alert('ad');
        // Resizes image for fullscreen
    }
});
```

## Tracing Workflow

```bash
# 1. Get page with video embed — find the iframe
curl -s "https://hahatv4.com/nnnn/program_view.php?id=10416" | grep -oP 'src="https://[^"]*getPlayer[^"]*"'

# 2. Get player page — extract the MP4 URL
curl -s -L "https://fvideostream.com/stream/getPlayer/57716" | grep -oP 'mp4_url\s*=\s*"[^"]+"'
# → mp4_url = "https://noonoo-e128.b-cdn.net/260603/{hash}.mp4"

# OR use browser console for full JS context:
# document.querySelectorAll('iframe').map(f => f.src)
# document.body.innerHTML.match(/mp4_url\s*=\s*"[^"]+"/)[0]

# 3. Check CDN status
curl -sI -k "https://noonoo-e128.b-cdn.net/260603/{hash}.mp4" \
  -H "Referer: https://fvideostream.com/"
# Headers show Content-Length, Accept-Ranges for active files

# 4. Check video metadata (duration, resolution):
ffprobe -v error -show_entries format=duration:stream=width,height,codec_name \
  -user_agent "Mozilla/5.0" \
  -headers "Referer: https://fvideostream.com/" \
  "https://noonoo-e128.b-cdn.net/260603/{hash}.mp4"

# 5. Check BunνyCDN edge node
dig A noonoo-e128.b-cdn.net
# Resolves to BunnyCDN edge IPs (typically multiple Anycast IPs)
```

## Peertube Comparison

| Aspect | BunnyCDN Pattern (hahatv4) | PeerTube |
|--------|---------------------------|----------|
| Protocol | Single MP4 (progressive download) | HLS (.m3u8 + .ts segments), ABR |
| CDN | BunnyCDN (centralized, paid per GB) | WebTorrent P2P (distributed, free peering) |
| Player | Clappr.js (v0.4.7, lightweight) | video.js + hls.js custom (feature-rich) |
| P2P | CDNbye + SwarmCloud (WebRTC, CDN-cost-reduction) | WebTorrent (BitTorrent protocol, core delivery mechanism) |
| Federation | None (centralized) | ActivityPub (federated, any instance interoperable) |
| Quality | Single fixed resolution | Multiple resolutions (ABR auto-switch) |
| Business | Ad-driven, copyright-infringing | Open-source (AGPLv3), community-operated |
| Cost model | BunnyCDN bandwidth + ad revenue | Self-hosted server cost + donations |

## Pitfalls

- **BunnyCDN custom domains are ephemeral**: They get suspended frequently. The b-cdn.net subdomain pattern is more stable but still identifiable.
- **Referer header check**: The BunnyCDN endpoint checks `Referer: https://fvideostream.com/`. Direct access without proper referer may return 403.
- **SSL issues**: Custom domains on BunnyCDN may have expired/invalid SSL certs. Use `-k` with curl for inspection.
- **Clappr init via JavaScript**: The MP4 URL is in an inline `<script>` block, not in HTML attributes. `curl` will find it with grep but browser context is needed for the full initialization code.
- **Clappr sources array format**: Player uses `{source: url, mimeType: "video/mp4"}` object format (not bare strings), so simple `<video src>` grep won't work — look for `mp4_url` variable.
- **No ABR**: Despite loading LevelSelector plugin, the player serves only one MP4 file. The plugin is present but non-functional (single source).
- **Video duration capture**: Duration is NOT in the HTML — it's only in the MP4 metadata. Use `ffprobe` or check the Clappr UI duration display element (`.media-control-indicator[data-duration]`).
- **Banner ad blocks controls**: The 20s banner overlay in bottom-right may overlap the player controls on mobile.
