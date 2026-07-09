# S3 Portal Scripts Migration (June 2026)

## What Changed

Two portal generation scripts were updated from local-path scanning to S3-based listing:

| Script | Before | After |
|--------|--------|-------|
| `gen-video-portal.py` | Scanned `/data/videos` + `/root/usadisk_downloads` | `rclone lsl rustfs:usadisk-videos/ --include "*.mp4"` |
| `gen-today-page.py` | Scanned `/data/videos` (os.listdir) | `rclone lsl rustfs:usadisk-videos/ --include "*.mp4"` + mtime filtering |

## Why

The pipeline scripts (`usadisk_pipeline_225_v3.py`, `usadisk_drama_download.py`) already uploaded files to S3 and deleted local copies. But the portal scripts still read from local directories that were empty after cleanup. This caused the portal pages to show 0 files.

## How

### rclone lsl output format
```
SIZE YYYY-MM-DD HH:MM:SS.NNNNNNNNN path/to/file.mp4
```

### Key changes in gen-video-portal.py
- `get_usadisk_files()` now calls `rclone lsl` instead of `os.listdir`
- `/data/videos` and `/root/usadisk_downloads` references removed
- Only root-level `.mp4` files (those without `/` in path) are included
- URLs generated as `/videos/{filename}` (Caddy proxies to MinIO S3)

### Key changes in gen-today-page.py
- Replaced `os.listdir(VIDEO_DIR)` with `rclone lsl`
- Date filtering done on parsed mtime from rclone output
- `/var/www/html` symlink fix: was pointing to `/data/html` (nonexistent) — replaced with actual directory

## Caddy Proxy

The ontvkorea.com Caddy block proxies `/videos/*` directly to MinIO S3 at `127.0.0.1:9000`:
```caddy
handle_path /videos/* {
    rewrite * /usadisk-videos{path}
    reverse_proxy http://127.0.0.1:9000
}
```

This means S3-sourced URLs (`/videos/filename.mp4`) work without local files.

## References

- Scripts: `~/.hermes/scripts/gen-video-portal.py`, `~/.hermes/scripts/gen-today-page.py`
- Cron jobs: `b05ca0a0e6e6` (온TV 비디오 포탈 갱신, every 15m), `57d34fc76a6a` (오늘의 다운로드 페이지 생성, every 15m)
- S3 remote: `rustfs:usadisk-videos`
- MinIO endpoint: `http://127.0.0.1:9000`
