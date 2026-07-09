---
name: caddy-server
category: devops
description: Manage Caddy web server — custom builds with xcaddy, module installation, binary replacement, configuration, and service lifecycle.
trigger: user asks to install, configure, update, or troubleshoot Caddy web server, add a module, or build a custom binary with xcaddy.
---

# Caddy Server Management

Manage Caddy web server including building custom binaries with third-party modules via xcaddy.

## Tooling

- **xcaddy**: `go install github.com/caddyserver/xcaddy/cmd/xcaddy@latest`
- **Caddy**: Custom-compiled binary lives at e.g. `/usr/bin/caddy`
- **Config**: Typically `/etc/caddy/Caddyfile`

## Build Custom Caddy with Modules

```bash
# Install xcaddy
go install github.com/caddyserver/xcaddy/cmd/xcaddy@latest
export PATH=$PATH:$(go env GOPATH)/bin

# Build with modules
cd /tmp
xcaddy build \
  --with github.com/author/module@latest

# Verify binary
test -f /tmp/caddy
```

### Pitfalls

1. **First build may fail transiently**: `xcaddy build` can exit 1 on first attempt if Go module downloads have transient issues (network, mod cache). Always retry once before diagnosing further.
2. **Go version**: Ensure Go is recent enough (1.21+ recommended for current Caddy). Older Go versions may fail to compile.
3. **Module versions**: When a module is new or unstable, pin to a specific commit/version instead of `@latest` to get reproducible builds.
4. **Output directory**: Build happens in the current working directory. Use `cd /tmp` or specify output path to avoid cluttering working dirs.

## Binary Replacement

```bash
# Backup existing binary
cp /usr/bin/caddy /usr/bin/caddy.bak.$(date +%Y%m%d)

# Copy new binary
cp /tmp/caddy /usr/bin/caddy
```

Always back up the existing binary before replacing. If the original binary has systemd integration (`setcap` for privileged ports), re-run `setcap cap_net_bind_service=+ep /usr/bin/caddy` after replacement.

## Configuration

Global options block (top-level `{ }`):
```
{
    # module-specific directives go here
}
```

Site blocks define listening ports and behaviors.

### Verify Module Loading

```bash
caddy list-modules | grep <module-name>
```

Exit code 0 means the module is compiled in and available.

## Service Lifecycle

```bash
# Reload (preferred — zero-downtime when Caddy is already running)
caddy reload --config /etc/caddy/Caddyfile

# Start (first time or after full stop)
caddy start --config /etc/caddy/Caddyfile

# Stop
caddy stop

# Systemd
systemctl restart caddy
```

`caddy reload` is preferred over `caddy restart` as it provides zero-downtime reloads.

## Troubleshooting

### Caddy fails to start: `status=200/CHDIR` + `Failed to connect stdout to the journal socket, ignoring: Permission denied`

This error pattern indicates two underlying issues:

1. **CHDIR failure**: Caddy's working directory (typically the caddy user's home, `/var/lib/caddy`) is missing, inaccessible, or has wrong ownership.
2. **Journal socket permission**: The caddy user lacks permission to write to systemd's journal socket — benign on its own, but noisy.

**Fix:**

```bash
# 1. Ensure the caddy user's home directory exists with correct ownership
sudo mkdir -p /var/lib/caddy
sudo chown -R caddy:caddy /var/lib/caddy
sudo chmod 755 /var/lib/caddy

# 2. Create/update the systemd override with explicit WorkingDirectory and journal output
sudo mkdir -p /etc/systemd/system/caddy.service.d
cat <<'EOF' | sudo tee /etc/systemd/system/caddy.service.d/override.conf
[Service]
WorkingDirectory=/var/lib/caddy
StandardOutput=journal
StandardError=journal
EOF

# 3. Reload systemd and start
sudo systemctl daemon-reload
sudo systemctl start caddy
systemctl status caddy
```

**Verification:** The service should show `active (running)` and `journalctl -u caddy.service` should show no CHDIR or permission errors.

**Root cause:** Often happens after a system update, user home directory cleanup, or if `/var/lib/caddy` was deleted/misconfigured during server maintenance.

### Caddy binary fails to bind to privileged ports (<1024)

After binary replacement (e.g., custom build with xcaddy), the `setcap` capability may be lost:

```bash
sudo setcap cap_net_bind_service=+ep /usr/bin/caddy
```

Verify with: `getcap /usr/bin/caddy` — should show `cap_net_bind_service=ep`.

## Verification

```bash
# Version check
caddy version

# Module check
caddy list-modules | grep <module>

# HTTP check
curl -s -o /dev/null -w "%{http_code}" http://localhost:80/

# Full health check
systemctl is-active caddy
journalctl -u caddy.service --no-pager -n 10
```

## Related

- See `references/caddy-defender-waf.md` for installing the caddy-defender WAF module specifically.
