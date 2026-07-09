# Video Portal — S3-Centric Unified Loops + USADISK Listing with Umami

## URL
**https://privseai.com/videos/** — unified video portal with Umami analytics tracking

## What It Shows
- **Loops videos** (132+, from MySQL DB) — card grid with views, likes, duration, date
- **USADISK MP4 files** from **S3** (`rustfs:usadisk-videos/`) — list with category icons, size, date
- **Umami tracking** — page visits counted on `umami.privseai.com` (website: privseai.com)

## S3-Centric Architecture (June 2026+)
Pipeline scripts download → S3 upload → delete local. Portal scripts no longer scan local paths.

```
USADISK pipeline → rclone copy → rustfs:usadisk-videos/
                                        ↓
                           rclone lsl --include "*.mp4"
                                        ↓
                    gen-video-portal.py / gen-today-page.py
                                        ↓
                              /var/www/dada-nav/videos/index.html
                              /var/www/html/today.html
```

## Generation Scripts

### Unified Portal: `~/.hermes/scripts/gen-video-portal.py`
- Cron: `every 15m` (no_agent, local delivery)
- Queries Loops MySQL (same as before): `docker exec loops-db ...`
- **USADISK section**: runs `rclone lsl rustfs:usadisk-videos/ --include "*.mp4"` to list MP4 files from S3
- Filters out `hls/` subdirectory entries (only root-level .mp4)
- Sorts by mtime (newest first)
- Categorizes files by keyword detection in filename (뉴스/드라마/예능/시사교양)
- Links point to `/videos/{filename}` → Caddy proxies to MinIO (:9000)
- Output: `/var/www/dada-nav/videos/index.html`

### Today's List: `~/.hermes/scripts/gen-today-page.py`
- Cron: `every 15m` (no_agent, local delivery)
- Runs `rclone lsl rustfs:usadisk-videos/ --include "*.mp4"`
- Filters by today's UTC date (parses mtime from rclone lsl output)
- Output: `/var/www/html/today.html` + `/root/puter/today.html`

### Key Implementation Detail: rclone lsl Output Format
```
<size_bytes> YYYY-MM-DD HH:MM:SS.NNNNNNNNN <path>
```
Parsing:
```python
parts = line.split(None, 3)
size = int(parts[0])
date_str = parts[1]
time_str = parts[2].split('.')[0]  # drop nanoseconds
fname = parts[3]
if '/' in fname: continue  # skip hls/ subdir
```

## Caddy Serving
```caddy
# ontvkorea.com — proxies video requests to local MinIO
handle_path /videos/* {
    rewrite * /usadisk-videos{path}
    reverse_proxy http://127.0.0.1:9000
}

# Today's download page
@today path /today /today/
rewrite @today /today.html
handle /today.html {
    root * /var/www/html
    file_server
}
```

Video requests go through `ontvkorea.com/videos/{filename}` → Caddy → MinIO S3 (:9000). No local file serving needed.

## Umami Setup
- **Umami URL**: https://umami.privseai.com
- **Website ID**: `7d3644bc-76f6-4a32-9e23-fc1e881d5980` (privseai.com site)

## Related Pages
- `https://ontvkorea.com/today/` — today's USADISK downloads only (gen-today-page.py, 15m cron)
- `https://privseai.com/videos/` — unified portal (gen-video-portal.py, 15m cron)

## ⚠️ Pitfalls
1. **rclone timeout**: If S3 is unreachable or slow, `rclone lsl --timeout 30s` fails silently → portal shows 0 files
2. **Today's date filter**: Uses UTC date (not KST). Files uploaded at 23:00 KST = 14:00 UTC on the same UTC day
3. **Empty local dirs**: `/data/videos/`, `/data/universe-videos/`, `/root/usadisk_downloads/` are NOT the data source anymore. Portal pages read from S3 directly
4. **Broken symlink**: `/var/www/html` was a broken symlink to `/data/html` (nonexistent). Fixed by replacing with real directory. If it breaks again, recreate: `rm -f /var/www/html && mkdir -p /var/www/html`
