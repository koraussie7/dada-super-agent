# Rclone Web GUI + WebDAV Setup

When you've set up an S3-compatible storage (RustFS, MinIO, etc.) and mounted it via rclone, you may also want companion services for administration and sync.

## Overview

| Service | Port | Purpose | Authentication |
|---------|:----:|---------|:--------------:|
| rclone Web GUI (rcd) | 5572 | Browser-based config & file management | HTTP Basic Auth |
| rclone WebDAV | 5573 | Read-only file access (Obsidian vault sync, etc.) | HTTP Basic Auth |

## Prerequisites

- rclone installed (v1.60+ recommended for modern VFS caching)
- S3 remote configured in `~/.config/rclone/rclone.conf`
- Bucket mounted or accessible

## Systemd Services

### Web GUI (rclone rcd)

```ini
# /etc/systemd/system/rclone-webgui.service
[Unit]
Description=Rclone Web GUI (rcd)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=root
ExecStart=/usr/bin/rclone rcd \
  --rc-user=admin \
  --rc-pass=CHANGE_ME \
  --rc-addr=:5572 \
  --rc-web-gui \
  --rc-web-gui-no-open-browser \
  --rc-serve
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### WebDAV

```ini
# /etc/systemd/system/rclone-webdav.service
[Unit]
Description=Rclone WebDAV for S3 bucket
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=root
ExecStart=/usr/bin/rclone serve webdav REMOTE:BUCKET \
  --addr=:5573 \
  --user=admin \
  --pass=CHANGE_ME \
  --read-only
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### Enable & Start

```bash
systemctl daemon-reload
systemctl enable --now rclone-webgui.service
systemctl enable --now rclone-webdav.service
```

### Firewall

```bash
ufw allow 5572/tcp comment 'rclone Web GUI'
ufw allow 5573/tcp comment 'rclone WebDAV'
```

## Verification

```bash
# Check services are running
systemctl is-active rclone-webgui.service rclone-webdav.service

# Check ports
ss -tlnp | grep -E "5572|5573"

# Test Web GUI (should return 200 with auth)
curl -s -u admin:CHANGE_ME -o /dev/null -w "%{http_code}" http://localhost:5572/

# Test WebDAV (should return 200 with auth)
curl -s -u admin:CHANGE_ME -o /dev/null -w "%{http_code}" http://localhost:5573/
```

## Pitfalls

- **Port conflicts**: Minima uses port 9001. If you're mapping RustFS console to 9001, change the Web GUI/WebDAV ports accordingly.
- **Web GUI shows empty remotes**: If you config-added the S3 remote AFTER starting the Web GUI, restart the service to pick up the config.
- **Docker `restart` vs `--force-recreate`**: A plain `docker compose restart` does NOT reload `.env` changes — use `docker compose up -d --force-recreate` to pick up new env vars.
- **When using rclone mount AND serve services together**, the mount systemd service (`rclone-storage.service`) should start before the webgui/webdav services if they depend on the bucket being mounted. Use `After=rclone-storage.service` in the webgui/webdav unit files if needed.
