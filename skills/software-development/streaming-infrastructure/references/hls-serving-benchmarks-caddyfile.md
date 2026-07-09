# HLS Serving Benchmarks & Caddyfile Fixes

Session: 2026-06-05 — HLS auto-transcode pipeline setup on universe.privseai.com

## Serving Path Benchmarks

| Path | Measured Speed | Configuration |
|:-----|:--------------:|:--------------|
| Caddy `file_server` → vda (240G) | **331 MB/s** | Direct file, no proxy |
| Caddy `file_server` → vdb (1T) | **64 MB/s** | Direct file, slower disk |
| Caddy → rclone serve → rustfs S3 | **6-12 MB/s** | rclone adds S3 protocol overhead |
| Caddy → reverse_proxy → backend | Variable | Depends on backend response time |

**Lesson:** rclone `serve` mode caps throughput at ~6-12 MB/s regardless of underlying disk speed. Replacing with Caddy `file_server` yields 30-50x improvement.

## Caddyfile Structure (Universe Block)

```caddy
universe.privseai.com {
    tls admin@privseai.com

    log {
        output file /var/log/caddy/access-universe.log
        format json
    }

    types {
        video/mp2t ts
        application/vnd.apple.mpegurl m3u8
    }

    route {
        # ── USADISK MP4 ──
        handle_path /s3/videos/* {
            root * /data/universe-videos
            file_server
            header Cache-Control "public, max-age=604800"
            header Accept-Ranges "bytes"
        }

        # ── HLS ──
        handle_path /hls/* {
            root * /data/universe-videos/hls
            @ts-file { path *.ts }
            header @ts-file Content-Type "video/mp2t"
            @m3u8-file { path *.m3u8 }
            header @m3u8-file Content-Type "application/vnd.apple.mpegurl"
            header Cache-Control "public, max-age=3600"
            header Vary Accept-Encoding
            file_server
        }

        # ── Static assets, IPFS, SPA fallback, etc. ──
        # ... (all handlers inside route)
    }
}
```

## HLS Transcode Pipeline (PeerTube-Style)

Storage layout:
```
/data/universe-videos/
├── video1.mp4, video2.mp4 ...       ← Source files (from S3 download)
├── .hls_state.json                   ← Transcode tracking state
└── hls/
    ├── video1/
    │   ├── playlist.m3u8
    │   └── seg_000.ts ... seg_NNN.ts
    └── video2/
        ├── playlist.m3u8
        └── ...
```

## HLS Workers

Two scripts exist (do not run both simultaneously — ffmpeg is CPU-heavy):

1. **`/root/scripts/hls_worker.py`** — systemd daemon (poll every 30s)
   - Runs as `universe-hls-worker.service`
   - Polls `/data/universe-videos/` for new `.mp4` files
   - Tracks state in `.hls_state.json`

2. **`/root/scripts/hls_transcode.py`** — batch mode (one-shot)
   - `python3 hls_transcode.py` — process all un-transcoded files
   - Called from USADISK pipeline after file copy

## MIME Type Fix

**Root cause:** Caddy served `.ts` segments as `text/vnd.trolltech.linguist` instead of `video/mp2t`. hls.js failed silently with opaque responses.

**Fix:** Named matcher inside `handle_path` block:
```caddy
@ts-file { path *.ts }
header @ts-file Content-Type "video/mp2t"
```

**Verification:**
```bash
curl -skI "https://universe.privseai.com/hls/test/seg_000.ts" | grep -i content-type
# → content-type: video/mp2t
```

## Git Push

Repo: `koraussie7/DADA-AI-VIDEO-UNIVERSE`
Commit: `4b69950` — "feat: HLS playlist as primary source (auto-transcoded, smooth seeking)"
Change: Added HLS (`application/x-mpegURL`) as primary source in `client/views/commons/videos/player.js` `buildSources()` method.
