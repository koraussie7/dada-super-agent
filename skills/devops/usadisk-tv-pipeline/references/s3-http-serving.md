# S3 HTTP Serving Architecture

Serves the `usadisk-videos` S3 bucket as a public HTTP endpoint via `rclone serve HTTP` behind Caddy.

## Component Stack

```
S3 Bucket (rustfs:usadisk-videos, :9000)
  │
  ▼
rclone serve http (PM2, :8093, read-only)
  │
  ▼
Caddy reverse_proxy (universe.privseai.com/s3/videos/)
  │
  ▼
Public URL: https://universe.privseai.com/s3/videos/{filename}
```

## Setup

### PM2 Daemon

```bash
# Start rclone serve as PM2 service
pm2 start rclone --name "s3-videos" -- serve http rustfs:usadisk-videos/ --addr :8093 --read-only --no-modtime

# Enable auto-start on boot
pm2 startup systemd
pm2 save
```

### Caddy Route

Add to the `universe.privseai.com` block in `/etc/caddy/Caddyfile`:

```caddy
handle_path /s3/videos/* {
    header Cache-Control "public, max-age=604800"
    header Accept-Ranges "bytes"
    reverse_proxy http://127.0.0.1:8093
}
```

### Port Conflict Note

Port 8091 is occupied by the Beszel monitoring dashboard (Docker). Use 8093 or another free port instead.

## Usage

### Direct Access

```bash
# List files (HTML directory listing)
curl http://127.0.0.1:8093/

# Get a file (Content-Type: video/mp4)
curl -o /tmp/video.mp4 "http://127.0.0.1:8093/filename.mp4"

# Via Caddy (public URL)
curl -o /tmp/video.mp4 "https://universe.privseai.com/s3/videos/filename.mp4"
```

### URL Encoding

Korean filenames require proper URL encoding. Python example:

```python
from urllib.parse import quote
url = "https://universe.privseai.com/s3/videos/" + quote("심우면 연리리_E11_720p.mp4")
# → https://universe.privseai.com/s3/videos/%EC%8B%AC%EC%9A%B0%EB%A9%B4%20%EC%97%B0%EB%A6%AC%EB%A6%AC_E11_720p.mp4
```

### Browser Playback

Direct URL loads as a native HTML5 `<video>` element automatically (correct Content-Type: `video/mp4`, streaming support via byte-range requests). Full controls (pause, volume, fullscreen, scrubber).

## DM External URL Registration

The S3 HTTP endpoint enables Dailymotion external URL uploads without local downloads:

```python
import requests

url = "https://universe.privseai.com/s3/videos/" + quote(filename)
resp = requests.post("https://api.dailymotion.com/videos",
    headers={"Authorization": f"Bearer {token}"},
    data={
        "url": url,
        "title": title,
        "channel": channel,
        "published": "true",
        "is_created_for_kids": "false",
    },
    timeout=120
)
```

**Performance**: ~3 seconds per file (any size) — DM fetches directly from S3, no local disk I/O.

## Verification

```bash
# Check daemon
pm2 list | grep s3-videos

# Test file access
curl -sI "http://127.0.0.1:8093/sample.mp4" | grep -E "200|Content-Type"

# Test via Caddy proxy
curl -sI "https://universe.privseai.com/s3/videos/sample.mp4" | grep -E "200|Content-Type"

# Browser test: open URL in browser, verify video plays with 1280x720
```

## Troubleshooting

- **Port conflict**: Check `ss -tlnp | grep <port>` before starting
- **Caddy 5xx**: Verify rclone serve is running (`pm2 list`), check Caddy reload status
- **403 from S3**: Never use direct S3 API URLs — always go through rclone serve which handles auth
- **HTTPS redirect**: Caddy auto-redirects HTTP→HTTPS (308), file access still works
