# rclone Web GUI Setup

Installed 2026-05-15 on privseai server (185.55.243.225).

## Installation

```bash
# Remove old apt version (if any)
apt remove -y rclone

# Install latest from rclone.org
curl -sLO https://downloads.rclone.org/rclone-current-linux-amd64.deb
dpkg -i rclone-current-linux-amd64.deb
```

Version installed: **v1.74.1** (from downloads.rclone.org, NOT apt — apt has v1.60.1 which lacks `--rc-web-gui` flag).

## Web GUI Service

Systemd service at `/etc/systemd/system/rclone-web.service`:

```ini
[Unit]
Description=rclone Web GUI (Remote Control Daemon)
After=network.target

[Service]
Type=simple
User=root
ExecStart=/usr/bin/rclone rcd --rc-web-gui --rc-addr :5572 --rc-user admin --rc-pass "dadaai2024" --rc-web-gui-no-open-browser
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### Management
```bash
systemctl status rclone-web
systemctl restart rclone-web
journalctl -u rclone-web --no-pager -n 20
```

## Access

| URL | Type | Notes |
|-----|------|-------|
| `http://185.55.243.225:5572/?login_token=YWRtaW46ZGFkYWFpMjAyNA%3D%3D` | Direct + token | ✅ Best — avoids browser auth popup issues |
| `http://185.55.243.225:5572/` | Direct | Use with `admin` / `dadaai2024` basic auth |
| `http://admin:dadaai2024@185.55.243.225:5572/` | Direct + inline auth | Works in most browsers |

**Credentials:** `admin` / `dadaai2024`

## Firewall

Port 5572 must be explicitly allowed in UFW:

```bash
ufw allow 5572/tcp comment 'rclone Web GUI'
```

## CORS Fix

The rclone Web GUI React app makes XHR/fetch requests to the rclone backend. Without CORS headers, the browser may block these requests, resulting in "fail to start operation error". Fix: add `--rc-allow-origin "*"` to the service command:

```ini
ExecStart=/usr/bin/rclone rcd --rc-web-gui --rc-addr :5572 --rc-user admin --rc-pass "PASSWORD" --rc-web-gui-no-open-browser --rc-allow-origin "*"
```

## Troubleshooting

### "fail to start operation error" in browser
1. **Check UFW**: `ufw status | grep 5572` — add rule if missing
2. **Use login_token URL**: Try `http://IP:5572/?login_token=<TOKEN>` instead of raw IP
   - Get token from `journalctl -u rclone-web --no-pager | grep login_token`
3. **CORS**: Ensure `--rc-allow-origin "*"` is in the ExecStart command
4. **Config file**: Create a basic config so the GUI has something to load:
   ```bash
   mkdir -p /root/.config/rclone
   cat > /root/.config/rclone/rclone.conf << 'EOF'
   [Local]
   type = local
   EOF
   systemctl restart rclone-web
   ```

### Service won't start
- Check `journalctl -u rclone-web --no-pager -n 50` for errors
- Ensure `--rc-web-gui` flag is supported (rclone v1.60+)

## Important Caveats

- rclone web GUI is a **React SPA** that uses absolute paths — **it does NOT work behind a Caddy subpath** like `/rclone/`. Use a subdomain (`rclone.privseai.com`) or direct IP:port access.
- The old apt version (v1.60.1) from Ubuntu repos lacks `--rc-web-gui` — always install from `downloads.rclone.org`.
- The `login_token` is base64-encoded `username:password`. Generate manually: `echo -n "admin:dadaai2024" | base64`
