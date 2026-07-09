# Caddy vs nginx Port Conflict Resolution

## Problem
```bash
systemctl start nginx
# → Job for nginx.service failed
journalctl -xeu nginx.service -n 10
# → bind() to 0.0.0.0:80 failed (98: Address already in use)
# → bind() to 0.0.0.0:443 failed (98: Address already in use)
```

## Diagnosis
```bash
# Find what's using ports 80/443
ss -tnlp | grep -E ":80 |:443 "
# → LISTEN 0 4096  *:80  *:*  users:(("caddy",pid=90754,fd=52))
# → LISTEN 0 4096  *:443 *:*  users:(("caddy",pid=90754,fd=53))

# Check Caddy config validity
caddy validate --config /etc/caddy/Caddyfile
```

## Root Cause
Caddy is already bound to ports 80/443 as the primary web server. nginx has site configs that also try to bind the same ports. Only one process can bind a port at a time.

## Fix Options

### Option A: Disable nginx (Caddy is primary)
```bash
systemctl disable --now nginx
```

### Option B: Reconfigure nginx for alternative ports
Change `listen 80; listen 443 ssl;` → `listen 8080; listen 8443 ssl;`

### Option C: Stop Caddy, start nginx instead
```bash
systemctl stop caddy && systemctl disable caddy
systemctl enable --now nginx
```

## Caddy Orphaned Handler Blocks
If `caddy validate` shows "parsed 'handle_path' as a site address, but it is a known directive", there are handler blocks outside any site block:

```bash
# Find them
grep -n "handle_path\|handle_route" /etc/caddy/Caddyfile | head -30
# Backup, edit, reload
cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.bak.$(date +%s)
# Remove orphaned blocks, then:
caddy fmt --overwrite /etc/caddy/Caddyfile
systemctl reload caddy
```
