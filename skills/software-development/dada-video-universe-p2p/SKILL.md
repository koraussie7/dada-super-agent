---
name: dada-video-universe-p2p
description: SwarmCloud P2P + HLS integration for DADA-AI-VIDEO-UNIVERSE (DTube fork + Minima blockchain)
---

# DADA-AI-VIDEO-UNIVERSE: SwarmCloud P2P + HLS Pipeline

## Repo
`koraussie7/DADA-AI-VIDEO-UNIVERSE` at `/root/dada-video-universe/`

Meteor 2.16 project (DTube fork). Client: Blaze templates + Clappr.js. Server: Meteor methods.

## Domain
The platform was hosted at `universe.privseai.com` and is now served from `dadatube.privseai.com`.
Universe.privseai.com issues a **308 redirect** to `dadatube.privseai.com` via Caddy.
Update all references (Caddy config, player.js source URLs, bookmark links) when changing domains.
Both domains share the same Caddy block for TLS auto-provisioning.

## SwarmCloud P2P SDK (@swarmcloud/hls v2.18)

### CDN URLs
- `https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/p2p-engine.min.js` — Main P2P engine (`P2PEngineHls` global)
- `https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/hls.min.js` — Bundled (hls.js + P2PEngineHls built-in, exports `SwarmCloudHls.Hls`, `SwarmCloudHls.P2PEngineHls`)
- `https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/clappr-p2p-plugin.min.js` — Clappr plugin (`SwarmCloudClapprPlugin` global, deprecated but works)
- `https://cdn.jsdelivr.net/npm/@swarmcloud/hls@latest/hlsjs-p2p-engine.min.js` — hls.js-only P2P engine

### Key API
```js
const engine = new P2PEngineHls({
  swarmId: 'dada-video-' + videoId,
  token: 'YOUR_SWARMCLOUD_TOKEN',
  debug: true,
  startFromSegmentOffset: 2,
  useHttpRange: true,
  maxConcurrentDownloads: 6,
  maxBufferSize: 60 * 1024 * 1024,
  onStats: (stats) => { /* { peers, p2p, cdn } */ }
})
// Bind to hls.js:
engine.hlsjsInstance = hls
```

### Files in Repo
| File | Role |
|---|---|
| `client/p2p-manager.js` | P2PManager singleton — init, attachToHls, getStats, cleanup |
| `client/views/commons/videos/player.js` | Clappr player + P2P multi-source chain |
| `server/methods/videoProcessing.js` | Meteor method `videos.processHLS` (fluent-ffmpeg) |
| `settings-development.json` | SwarmCloud token config |

## Integrated Multi-Tab UI

The root `index.html` at `universe.privseai.com` replaces the React SPA with a single-page multi-tab UI combining player, upload, and browsing. See `references/universe-integrated-ui.md`.

## References

## FFmpeg HLS Optimization (SwarmCloud P2P)

### Must-use flags
| Flag | Value | Why |
|---|---|---|
| `-hls_time` | 4 | 4s segments (P2P optimal — needs length for tracker connection, avoid overhead) |
| `-g` | 48 | GOP = segment_duration × framerate (4 × 12 = 48) |
| `-keyint_min` | 48 | Min GOP same as max → strict keyframe alignment |
| `-sc_threshold` | 0 | Disable scene-change keyframes (inconsistent segment lengths) |
| `-force_key_frames` | `expr:gte(t,n_forced*4)` | Force keyframe every 4s |
| `-hls_flags` | `independent_segments` | All segments independently decodable |
| `-hls_playlist_type` | `vod` | Static playlist (VOD) |
| `-hls_segment_type` | `mpegts` | .ts format (best compatibility) |

### Full ffmpeg command
```bash
ffmpeg -i input.mp4 \
  -profile:v baseline -level 3.0 \
  -c:v libx264 -preset fast -crf 23 \
  -g 48 -keyint_min 48 -sc_threshold 0 \
  -force_key_frames "expr:gte(t,n_forced*4)" \
  -c:a aac -b:a 128k -ar 48000 \
  -vf "scale=-2:720" \
  -f hls \
  -hls_time 4 \
  -hls_playlist_type vod \
  -hls_list_size 0 \
  -hls_flags independent_segments \
  -hls_segment_type mpegts \
  -hls_segment_filename "segments/%03d.ts" \
  output/playlist.m3u8
```

### HLS Worker Scripts
- `/root/scripts/hls_worker.py` — Polling watcher (systemd, 30s interval)
- `/root/scripts/hls_transcode.py` — Batch transcoder

## Upload API

### Endpoint
```
POST https://universe.privseai.com/upload-video
Content-Type: multipart/form-data
Field: file (MP4 only, max 10GB)
```

### Upload Server
FastAPI at `/root/scripts/universe-upload-server.py` on port 8766.
Caddy: `handle /upload-video* { reverse_proxy localhost:8766 }`

### Upload Page
`https://universe.privseai.com/upload.html` — Drag-and-drop UI with progress bar.

## Test Player
`https://universe.privseai.com/hls-test.html`

4 engine modes:
1. **SwarmCloud P2P** — `P2PEngineHls` + hls.js (recommended)
2. **Clappr + SwarmCloud** — Clappr.js with `SwarmCloudClapprPlugin`
3. **SwarmCloud Bundled** — `hls.min.js` (hls.js internal)
4. **hls.js (CDN only)** — Plain, no P2P (baseline comparison)

## CDN Chain (player.js)
1. HLS (P2P via SwarmCloud)
2. Caddy SSD Cache (`/ipfs/{hash}`)
3. PeerTube CDN edge (kr/us/eu)
4. IPFS Gateway (Caddy proxy)
5. Direct IPFS
6. Bunny CDN fallback

## Pitfalls
- Caddy `handle_path /upload*` strips the `/upload` prefix — use `handle` for API routes, `handle_path` only for static file serving where prefix stripping is desired
- `handle_path /upload*` matches `/upload.html` and strips `/upload` → looks for `.html` file (wrong!). Use direct `handle /upload.html` or SPA fallback
- File permissions: `upload.html` must be `644` (Caddy runs as non-root)
- `@swarmcloud/hls` npm package v1.0.2 is a **different project** (Hypercore gallery) — don't confuse with `@swarmcloud/hls` CDN SDK v2.18
- package.json may have merge conflicts (HEAD vs feature branch) — resolve before npm install
- Merge conflicts: use `--legacy-peer-deps` for npm install due to sequelize-typescript peer dep issues
- **Caddy file permissions (600 → 644)**: When creating static files with write_file, they get `-rw-------` (600) permissions. Caddy runs as a non-root user and cannot read them, returning 404. After creating any static file served by Caddy, run: `find /var/www/universe -type f -exec chmod 644 {} \\;`
- **Caddy `redir` + domain migration**: When redirecting old domain to new, place the redirect block OUTSIDE the new domain's server block as a separate site block. Nesting it inside the new domain produces invalid Caddyfile structure.
