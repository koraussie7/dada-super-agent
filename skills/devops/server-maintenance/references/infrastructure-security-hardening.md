# Infrastructure Security Hardening

Capture of procedures and patterns from multi-server security hardening sessions (May 2026).

## Session Pattern: Full Security Audit + Hardening

When asked to "check server security and fix immediately", follow this sequence:

### 1. Discovery — Inventory All Exposed Ports & Services

```bash
# All listening ports
ss -tlnp | grep LISTEN

# Current firewall rules
ufw status numbered

# All public network interfaces
ip addr show | grep "inet " | grep -v 127.0.0.1
```

### 2. Firewall Cleanup — Reset to Minimal

**Problem:** Over months of adding services, UFW accumulates 50-100+ rules including dangerous ones (PostgreSQL, SMTP, Syncthing, rclone, LocalAI, debug ports all open to Anywhere).

**Fix:** Reset and only keep SSH (rate-limited), HTTP, HTTPS:

```bash
ufw --force reset
ufw default deny incoming
ufw default allow outgoing
ufw limit 22/tcp comment 'SSH rate-limited'
ufw allow 80/tcp comment 'HTTP'
ufw allow 443/tcp comment 'HTTPS'
# Add Tailscale interface for admin services
ufw allow in on tailscale0 comment 'Tailscale full access'
ufw --force enable
```

**Backup first:**
```bash
ufw status numbered > /root/ufw_backup_$(date +%Y%m%d_%H%M%S).txt
```

### 3. SSH Hardening

**⚠️ CRITICAL PITFALL — Systemd Socket Activation:** On modern Ubuntu/Debian (24.04+), SSH uses **systemd socket activation** (`ssh.socket`). Changing `Port` in `/etc/ssh/sshd_config` alone has **NO EFFECT** because the socket listens on port 22 directly through systemd, bypassing sshd_config. You MUST override `ssh.socket` via systemd drop-in:

```bash
# Changing SSH port requires BOTH changes:
# 1. sshd_config change
sed -i 's/^#Port 22/Port 23456/' /etc/ssh/sshd_config

# 2. systemd socket override (REQUIRED on Ubuntu 24.04+)
mkdir -p /etc/systemd/system/ssh.socket.d
cat > /etc/systemd/system/ssh.socket.d/port.conf << 'EOF'
[Socket]
ListenStream=
ListenStream=0.0.0.0:23456
ListenStream=[::]:23456
FreeBind=yes
EOF
systemctl daemon-reload
systemctl restart ssh.socket
systemctl restart ssh.service
```

The **empty** `ListenStream=` line **clears** the default port list before adding the new one.

**⚠️ Pitfall — Keep port 22 as fallback:** Some ISPs block high ports. Before committing to a single new port, keep 22 as secondary:

```bash
# sshd_config: multi-port
sed -i 's/^Port 23456/Port 23456\nPort 22/' /etc/ssh/sshd_config

# socket drop-in: multi-port
cat > /etc/systemd/system/ssh.socket.d/port.conf << 'EOF'
[Socket]
ListenStream=
ListenStream=0.0.0.0:23456
ListenStream=[::]:23456
ListenStream=0.0.0.0:22
ListenStream=[::]:22
FreeBind=yes
EOF
```

**Sequence:** Add new port → test connectivity → only remove port 22 after user confirms.

**Critical:** Disable password auth, enable key-only. **Only do this if `authorized_keys` is populated and tested.**

```bash
# Check keys exist first
cat /root/.ssh/authorized_keys

# Backup
cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak.$(date +%Y%m%d)

# Apply hardening
sed -i 's/^#\?PermitRootLogin.*/PermitRootLogin prohibit-password/' /etc/ssh/sshd_config
sed -i 's/^#\?PasswordAuthentication.*/PasswordAuthentication no/' /etc/ssh/sshd_config
sed -i 's/^#\?ChallengeResponseAuthentication.*/ChallengeResponseAuthentication no/' /etc/ssh/sshd_config
sed -i 's/^#\?UsePAM.*/UsePAM no/' /etc/ssh/sshd_config

# Reload
systemctl reload sshd
```

### 4. fail2ban — Install & Configure

```bash
apt-get install -y fail2ban

cat > /etc/fail2ban/jail.local << 'EOF'
[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 5

[sshd]
enabled = true
port = ssh
filter = sshd
logpath = /var/log/auth.log
maxretry = 3
bantime = 86400
EOF

systemctl restart fail2ban
systemctl enable fail2ban
```

**Add recidive jail for persistent attackers** (repeat offenders who come back after ban expires get banned for 30 days):

```bash
cat >> /etc/fail2ban/jail.local << 'EOF'

[sshd-ddos]
enabled = true
port = ssh
filter = sshd-ddos
logpath = /var/log/auth.log
maxretry = 2
bantime = 604800
findtime = 120

[recidive]
enabled = true
logpath = /var/log/fail2ban.log
maxretry = 3
bantime = 2592000
findtime = 86400
EOF

systemctl restart fail2ban
```

**⚠️ Pitfall — `sshd-ddos` filter file may not exist on fresh installs:** Adding the `[sshd-ddos]` jail will cause `fail2ban-client reload` to fail silently if `/etc/fail2ban/filter.d/sshd-ddos.conf` doesn't exist. Check and create it first:

```bash
if [ ! -f /etc/fail2ban/filter.d/sshd-ddos.conf ]; then
  cat > /etc/fail2ban/filter.d/sshd-ddos.conf << 'FILTER'
[Definition]
failregex = ^%(__prefix_line)sDid not receive identification string from <HOST>\s*$
            ^%(__prefix_line)sConnection closed by <HOST>\s*$
ignoreregex =
FILTER
  echo "Created sshd-ddos filter"
fi
```

**⚠️ Pitfall — `fail2ban-client reload` may kill the active SSH session:** When running fail2ban reload over a remote SSH connection, the reload can terminate the SSH session itself (fail2ban re-reads log files causing SSH daemon interactions that briefly restart the process). This leaves the remote script incomplete. Workarounds:
- Use `nohup` or `screen` to keep the script alive: `screen -dm bash -c 'fail2ban-client reload && systemctl restart fail2ban'`
- Or combine all fail2ban config changes BEFORE the reload, so no further commands are needed after it
- Or use `fail2ban-client restart` instead of `reload` (more aggressive but more reliable remotely)

**Note:** If you changed SSH port, update `port = ssh` to `port = 23456` in all jail sections, or set port in `[DEFAULT]`.

### 5. Database Binding Fix

Databases (PostgreSQL, MongoDB, MariaDB) that listen on `0.0.0.0` are an immediate critical risk:

```bash
# PostgreSQL
sed -i "s/^listen_addresses = '.*'/listen_addresses = 'localhost'/" /etc/postgresql/*/main/postgresql.conf
systemctl restart postgresql

# MongoDB — bind to localhost
# Check /etc/mongod.conf for bindIp

# MariaDB — check bind-address in /etc/mysql/mariadb.conf.d/
```

### 6. .env & Credential File Permissions

```bash
chmod 600 /path/to/project/server/.env
find /root -maxdepth 4 -name ".env" -exec chmod 600 {} \; 2>/dev/null
chmod 700 /root/.ssh/
chmod 600 /root/.ssh/authorized_keys
```

### 7. PM2 Log Rotation

```bash
pm2 install pm2-logrotate
pm2 set pm2-logrotate:max_size 10M
pm2 set pm2-logrotate:retain 5
pm2 set pm2-logrotate:compress true
```

### 8. Multi-Server Pattern (SSH Pipe)

For remote servers, pipe commands via SSH (no temp files, avoids heredoc escaping issues):

```bash
ssh -o StrictHostKeyChecking=no root@<REMOTE_IP> "bash -s" << 'REMOTESCRIPT'
set -e
# All commands run on remote server
ufw --force reset
ufw default deny incoming
ufw default allow outgoing
ufw limit 22/tcp comment 'SSH rate-limited'
ufw allow 80/tcp comment 'HTTP'
ufw allow 443/tcp comment 'HTTPS'
ufw --force enable

# SSH hardening — NOTE: remote may also use socket activation!
# Check with: systemctl status ssh.socket
cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak
sed -i 's/^#\\?PermitRootLogin.*/PermitRootLogin prohibit-password/' /etc/ssh/sshd_config
sed -i 's/^#\\?PasswordAuthentication.*/PasswordAuthentication no/' /etc/ssh/sshd_config
systemctl reload sshd

# fail2ban
apt-get install -y fail2ban
# ... configure jail.local ...

# Database
sed -i "s/^listen_addresses = '.*'/listen_addresses = 'localhost'/" /etc/postgresql/*/main/postgresql.conf
systemctl restart postgresql

# Report
echo "=== FINAL UFW ==="
ufw status numbered
echo "=== DANGEROUS PORTS REMAINING ==="
ss -tlnp | grep '0.0.0.0:' | grep -vE ':22\\b|:80\\b|:443\\b' || echo "None"
REMOTESCRIPT
```

### 9. Tailscale-Only SSH Access (UFW Interface Restriction)

For maximum SSH security without changing the port, restrict SSH to only the Tailscale network interface.

**Best for:** Servers where the ISP blocks non-standard ports (common with VNPT, mobile networks, corporate firewalls), making port-based SSH obfuscation ineffective.

**Approach:** Remove the public `22/tcp` UFW rule and rely on the Tailscale interface `ALLOW` rule for SSH access.

#### Step 1: Check Tailscale Status

```bash
tailscale ip -4              # → e.g. 100.92.78.41
tailscale status             # Connected devices in tailnet
```

Ensure the user's connecting device is in the tailnet.

#### Step 2: Remove Public SSH Access in UFW

```bash
# Delete the public SSH rule
ufw delete limit 22/tcp

# Verify Tailscale interface is allowed (full access)
ufw allow in on tailscale0 comment 'Tailscale full access'
```

#### Step 3: Verify

```bash
# From the server itself — this will show "open" even when it's blocked
# (because localhost routing bypasses UFW)
timeout 3 bash -c 'echo >/dev/tcp/<PUBLIC_IP>/22 && echo "INTERNAL: OK"' 2>/dev/null || echo "INTERNAL: FAIL"
```

**⚠️ IMPORTANT:** TCP connection to the server's own public IP from the server itself routes through `lo` (loopback), not the external interface. UFW allows all loopback traffic. The self-test is misleading. Only test from a DIFFERENT machine on the internet.

#### Step 4: User Connects via Tailscale

```bash
ssh root@100.X.X.X          # Tailscale IP
# OR if MagicDNS is on:
ssh root@<hostname>          # e.g. ssh root@privseai
```

#### Fallback: ISP Blocks Tailscale UDP

Some restrictive networks block the WireGuard UDP port that Tailscale uses. In that case:

1. Install Tailscale on the user's device anyway — Tailscale has DERP relay servers that work over TCP/HTTPS when direct UDP is blocked
2. If still blocked, keep port 22 open but enable key-only auth + fail2ban as the primary defense

#### Pitfalls

- **Self-test deception:** Connecting to the server's own public IP from within the server will always succeed because of loopback routing. Don't be fooled.
- **UFW DENY vs UFW delete limit:** If you previously blocked an IP with `ufw deny from <IP>`, that rule affects ALL ports including Tailscale. If the user's dynamic IP was mistakenly blocked, they can't reach the server at all — not even via Tailscale. Verify before applying DENY rules.
- **Fail2ban still useful:** Even with Tailscale-only SSH, keep fail2ban running. Tailscale traffic is still subject to fail2ban rules if someone with tailnet access launches an attack.
- **Don't remove UFW rules for Tailscale:** The `tailscale0` interface rule allows ALL ports, not just SSH. This is by design — Tailscale is your private network, and the server should trust all traffic arriving through it.

### Real-World Example: Two Server Security Audit

| Component | Server 225 (185.55.243.225) | Server 110 (185.55.240.110) |
|-----------|---------------------------|---------------------------|
| UFW Rules Before | **96 rules** — everything open | **26 rules** — everything open |
| UFW Rules After | **4 rules** (SSH, HTTP, HTTPS, Tailscale) | **4 rules** (SSH, HTTP, HTTPS) |
| SSH Before | `PermitRootLogin yes`, `PasswordAuthentication yes` | Same |
| SSH After | `PermitRootLogin prohibit-password`, `PasswordAuthentication no` | Same |
| fail2ban Before | Not installed | Not installed |
| fail2ban After | Installed + SSH jail (3 → 24h ban) | Installed + SSH jail |
| PostgreSQL | Not running | **0.0.0.0:5433 → fixed to localhost** |
| Exposed web services | 8000, 8080, 8766, 8643, 8899, 25, 11434, 8384, 22000, 5572, etc. | 8000, 8080, 8090, 8501, 8008, 5433, etc. |
| .env permissions | Secured to 600 | Not checked (separate server) |

### Common Dangerous Exposures Found

These ports were found open to Anywhere across both servers and blocked:

- **5433** — PostgreSQL (critical: full DB access)
- **25** — SMTP (spam relay risk)
- **11434** — Ollama/LocalAI (unauthenticated model inference)
- **8384** — Syncthing GUI (admin interface)
- **5572/5573** — rclone Web GUI/WebDAV
- **22000/21027** — Syncthing sync/discovery
- **8000** — DADA API (direct access, no Caddy auth)
- **8501** — Streamlit (unauthenticated)
- **8090** — STT service

### Quick Verification After Hardening

```bash
# 1. UFW only has SSH/HTTP/HTTPS
ufw status numbered 2>/dev/null | grep -cE "^\s*\[\s*\d+\]"
# → Should return 3-6 rules total

# 2. No services listening on 0.0.0.0 except 22,80,443
ss -tlnp | grep '0.0.0.0:' | grep -vE ':22\b|:80\b|:443\b' | grep -v '127.0.0.1:' || echo "✅ Clean"

# 3. SSH is key-only
grep "^PasswordAuthentication" /etc/ssh/sshd_config | head -1
# → Should show "PasswordAuthentication no"

# 4. fail2ban is running and has banned at least 0 bad IPs
fail2ban-client status sshd 2>/dev/null | grep "Total banned"

# 5. Backend services still work through Caddy
curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health
# → Should return 200

# 6. Verify SSH socket listening on the expected port
ss -tlnp | grep ssh
# → Should show the new port, not 22 if socket activated
```
