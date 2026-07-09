# rclone Web GUI Setup Cheatsheet

## Install
```bash
curl -sLO https://downloads.rclone.org/rclone-current-linux-amd64.deb
dpkg -i rclone-current-linux-amd64.deb
rclone version
```

## Systemd Service
File: `/etc/systemd/system/rclone-web.service`

```ini
[Unit]
Description=rclone Web GUI (Remote Control Daemon)
After=network.target

[Service]
Type=simple
User=root
ExecStart=/usr/bin/rclone rcd --rc-web-gui \
  --rc-addr :5572 \
  --rc-user admin \
  --rc-pass "PASSWORD" \
  --rc-web-gui-no-open-browser \
  --rc-allow-origin "*"
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

## Commands
```bash
systemctl daemon-reload
systemctl enable rclone-web
systemctl start rclone-web
systemctl status rclone-web --no-pager -l
journalctl -u rclone-web --no-pager -n 20 --output cat
```

## UFW
```bash
ufw allow 5572/tcp comment 'rclone Web GUI'
ufw reload
```

## Caddy Proxy
```
rclone.example.com {
    tls internal
    reverse_proxy localhost:5572
    encode gzip zstd
}
```

## Access URLs
| Method | URL | Notes |
|--------|-----|-------|
| Direct HTTP | `http://SERVER_IP:5572/` | Port may be blocked by ISP |
| Via Caddy | `https://rclone.example.com/` | Works through Cloudflare CDN |
| Login token | `https://rclone.example.com/?login_token=BASE64` | Avoids auth popup |

## Login Flow
The rclone Web GUI React app has its **own login form** (not browser basic auth):
1. Access the URL → server returns 401 → React app loads and shows "Sign In" page
2. Enter Username + Password in the in-app form
3. React app stores authentication for subsequent API calls

The login_token from the server log can also be used to auto-authenticate.

## Login Token
Extract from journalctl:
```bash
journalctl -u rclone-web | grep "login_token"
```
Token is base64(`admin:password`).

## Cloudflare Considerations
- `tls internal` generates a self-signed cert
- Requires Cloudflare SSL mode set to **Full** (not Full Strict)
- If user gets 525 error → switch Cloudflare to Full mode
