# Server Topology Update — 110/Muhantube Dependency Removed (2026-05-28)

## What Changed

As of 2026-05-28, the 110 server dependency for video/Loops has been **completely removed**. All previously 110-dependent services now run locally on the 225 server.

## Source Code Migration

The following projects were rsync'd from 110→225 (build artifacts excluded):

| Project | Size | Location on 225 | Notes |
|---------|------|-----------------|-------|
| DADA-AI | 1.7GB | `/root/DADA-AI/` | Also `dada-super-agent/` (newer, actively running) |
| dada-video | 268MB | `/root/dada-video/` | TypeScript video platform |
| dtube-fork | 9.1MB | `/root/dtube-fork/` | Meteor-based DTube |
| holaboss-ai | 426MB | `/root/holaboss-ai/` | HolaBoss AI project |
| enatega | 1.2GB | `/root/enatega/` | Multi-vendor food delivery |

## Dependency Removal: Code Changes

### Env Vars (`.env` at `/root/DADA-AI/server/.env`)
```
LOOPS_API_URL=                  # Was: http://185.55.240.110:8080/api
VIDEO_HOST=https://privseai.com # Was: https://dada.privseai.com/videos
HOME_VIDEOS_DIR=/root/youtube_shorts
```

### server.py (legacy)
- `import shutil` added
- CORS: `muhantube.com` removed from allow_origins
- SCP to 110 → local `shutil.copy2` to youtube_shorts

### DADA-AI/server/ (modular, actively running)
| File | Change |
|------|--------|
| `app/routers/legacy_routes.py` | LOOPS_API_URL default `""`, VIDEO_HOST default `https://privseai.com` |
| `app/routers/platform_routes.py` | SSH to 110 removed, local youtube_shorts scan; from_110 var removed |
| `app/routers/cors_proxy.py` | MUHAN_BASE changed to `privseai.com` |
| `app/routers/media_proxy.py` | DADA_MEDIA_* changed to localhost/privseai.com |
| `tiktok_feed_api.py` | TIKTOK_VIDEO_DIR → `/root/youtube_shorts` |

### Server Restart
- `pm2 restart dada-ai-server --update-env` (6 restarts total)
- Feed verified: 20 videos, all `https://privseai.com/tiktok/...` URLs

## What's Still on 110 (Not Migrated)

These services were not part of the video dependency removal and remain on 110:
- Matrix Synapse (chat server, port 8008)
- 3PL logistics (Docker stack)
- kbizlink Next.js (port 3001)
- MariaDB, MongoDB, Redis (system databases)
