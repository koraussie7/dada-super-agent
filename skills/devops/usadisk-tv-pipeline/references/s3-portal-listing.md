# S3 Portal Listing Technique — `rclone lsl`

Portal scripts (`gen-video-portal.py`, `gen-today-page.py`) list S3 files instead of local directories because pipeline scripts delete local temp files after upload.

## The Pattern

```python
import subprocess
from datetime import datetime, timezone
from urllib.parse import quote

S3_REMOTE = "rustfs:usadisk-videos"

result = subprocess.run(
    ["rclone", "lsl", S3_REMOTE, "--include", "*.mp4", "--timeout", "30s"],
    capture_output=True, text=True, timeout=60
)

files = []
for line in result.stdout.strip().split('\n'):
    line = line.strip()
    if not line:
        continue
    # rclone lsl output format:
    # SIZE YYYY-MM-DD HH:MM:SS.NNNNNNNNN path/to/file.mp4
    parts = line.split(None, 3)
    if len(parts) < 4:
        continue
    size = int(parts[0])
    date_str = parts[1]
    time_str = parts[2].split('.')[0]  # strip nanoseconds
    fname = parts[3]

    # Only root-level .mp4 (skip hls/ subdir)
    if '/' in fname:
        continue

    mtime = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
    mtime = mtime.replace(tzinfo=timezone.utc)

    # Category detection from filename
    name_lower = fname.lower()
    if '뉴스' in name_lower or 'news' in name_lower:
        cat = '📰 뉴스'
    elif '드라마' in name_lower or 'drama' in name_lower:
        cat = '🎬 드라마'
    elif '예능' in name_lower or '연애' in name_lower:
        cat = '🎯 예능'
    elif '시사' in name_lower or '교양' in name_lower:
        cat = '📺 시사교양'
    else:
        cat = '📺 기타'

    size_str = f'{size/1e9:.1f} GB' if size > 1e9 else f'{size/1e6:.0f} MB'
    files.append({
        'cat': cat,
        'name': fname,
        'size': size_str,
        'mtime': mtime,
        'path': f'/videos/{quote(fname)}'  # Caddy proxies → MinIO S3
    })
```

## Key Differences from Local `os.listdir`

| Aspect | Old (local) | New (S3) |
|--------|-------------|----------|
| Source | `os.listdir('/data/videos')` | `rclone lsl rustfs:usadisk-videos/` |
| mtime | `os.path.getmtime()` | Parsed from rclone lsl output (UTC) |
| Filter by date | Python `datetime` comparison | Same, but with parsed mtime |
| File URL | `/videos/{name}` (local file_server) | `/videos/{name}` (Caddy → MinIO proxy) |

## Pitfalls

- **`rclone lsl` includes subdirectory files** — filter with `if '/' in fname: continue` to skip `hls/` segments
- **rclone timeout** — always set `--timeout 30s` and `timeout=60` in subprocess
- **No matching today's files** — `today()` may show 0 files; that means no pipeline ran today (normal)
- **Broken `/var/www/html` symlink** — `/var/www/html → /data/html` may be broken; `rm -f /var/www/html && mkdir -p /var/www/html` before writing
