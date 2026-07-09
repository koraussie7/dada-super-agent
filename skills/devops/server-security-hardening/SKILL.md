---
name: server-security-hardening
description: Complete server security hardening — UFW firewall, fail2ban, SSH port change, security updates, and swap setup. For new servers or clean installations.
---

# Server Security Hardening

## When to Use
- Setting up a **new server** for the first time
- After a **clean OS install**
- When user says "보안점검 해줘" or "서버 보안" or "서버상태 체크"
- Multi-server cluster: this skill covers the pattern for **each server in the cluster**
- Individual host blocking or SSH key propagation

## Prerequisites — Check Context First

**Before any server work, check existing context:**
1. **Obsidian vault** — the user stores server configs, credentials, tool notes, and past findings there. Run `obsidian` search for the server name, IP, or related keywords. User explicitly insists: "옵시디언 모르면 무조건 옵옵시디언체크" (always check Obsidian first).
2. **Memory** — check for user preferences, past server work, and known tool locations.
3. **~/.ssh/config** — known host configurations, key mappings, and proxy/jump hosts.

## Access Methods

Servers may be reachable via different routes. **Always determine which works FIRST** before assuming the server is down.

| Access method | Command pattern | Notes |
|--------------|----------------|-------|
| Direct public IP | `ssh root@<ip>` | Standard |
| **Tailscale** 🥇 | `ssh root@<tailscale-ip>` | Private mesh, no UFW interference. **Try this FIRST when public IP times out** |
| **sshpass** (password auth) | `sshpass -p '<pw>' ssh user@<host>` | For servers with password-only auth |
| **Jump host** | `ssh -J root@<jump-ip> root@<target-ip>` | Via another server |

**Tailscale note:** UFW rules do NOT affect Tailscale interface (tailscale0) traffic — SSH on Tailscale IP will always work regardless of UFW allow/deny rules on public ports. **If the user says public IPs time out from their machine, the first question should be: "Are you on the Tailscale network? Use the 100.x.x.x IP instead."**

**⚠️ Pitfall — "Public IP timeout" ≠ "server is down":** When a user reports connection timeout (not connection refused), it usually means:
- Their machine is on a different network (different ISP, different country)
- A firewall between them and the server drops packets silently
- Solution: check Tailscale connectivity, or set up an SSH jump host via a machine that HAS access
- Run `curl -s ifconfig.me` on the server to check its actual public IP (may differ from expected IP due to NAT)

## Steps

### 0. Assess Server Specs First
```bash
hostname && cat /etc/os-release | head -3 # Ubuntu 22.04 vs 24.04 matters
echo "CPU:" && nproc
echo "MEM:" && free -h
echo "DISK:" && df -h /
echo "SWAP:" && free -h | grep Swap
echo "SERVICES:" && systemctl list-units --type=service --state=running | grep -E "ssh|ufw|fail2ban"
```

### 0b. Network Discovery

When the user's environment has multiple servers, discover them before proceeding:

```bash
# 1. Check Tailscale network (if installed)
tailscale status
# → Shows: <tailscale-ip> <hostname> <user> <os>
# Note which hosts are known servers vs personal machines

# 2. Check known_hosts and SSH config
cat ~/.ssh/config
cat ~/.ssh/known_hosts | awk '{print $1}' | sort -u

# 3. Scan same subnet for SSH ports (netcat)
# For each known subnet (e.g. 185.55.240.x, 185.55.243.x):
for ip in 185.55.240.{110..120}; do
  timeout 1 bash -c "echo >/dev/tcp/\$ip/2222" 2>/dev/null && echo "✅ \$ip:2222 OPEN" || true
  timeout 1 bash -c "echo >/dev/tcp/\$ip/22" 2>/dev/null && echo "  └─ \$ip:22 also open" || true
done

# 4. Check Docker network for other containers running SSH
docker ps --format '{{.Names}} {{.Ports}}' 2>/dev/null | grep -i ssh
```

**Cross-reference discovered hosts** with Obsidian notes and memory to identify which belong to the user and which are third-party.

**⚠️ Pitfall — port 22 open on a discovered host does NOT mean it's your server.** Always verify by checking the hostname, known keys, and Obsidian notes before accessing or blocking a discovered host. The user may not know about it either — report findings and let them decide.

**⚠️ Ubuntu 22.04 vs 24.04:**
```bash
# Which service name?
systemctl list-units | grep -E "ssh\\.service|sshd\\.service"
# Is socket activation active?
systemctl list-sockets | grep ssh
# If ssh.socket appears, port changes need socket drop-in (see below)
```

### 1. SSH Port Change

**⚠️ CRITICAL: Validate BEFORE reloading.** A syntax error kills sshd instantly and locks you out of both old and new ports. Always run `sudo sshd -t` (exit 0 = OK, non-zero = ERROR) before any reload.

#### Ubuntu ≤ 22.04 (standalone sshd — traditional approach)

```bash
# SAFE approach — add new port, keep old, test, then remove old later
# First check if Port line exists
grep '^Port' /etc/ssh/sshd_config || echo "Port 22" | sudo tee -a /etc/ssh/sshd_config

# Uncomment if Port 22 was commented out (Ubuntu default)
sudo sed -i 's/^#Port 22/Port 22/' /etc/ssh/sshd_config

# Add new port AFTER the existing Port line (safer than inline replacement)
sudo sed -i '/^Port 22/a Port 2222' /etc/ssh/sshd_config

# ⚠️ AVOID this fragile approach — it can produce 'noPort' garbage if the
#    Port line doesn't match as expected or on non-GNU sed:
#   sed -i 's/^Port 22/Port 2222\\\\nPort 22/'

# VALIDATE syntax FIRST (MANDATORY — skip this and you risk being locked out):
sudo sshd -t
if [ $? -ne 0 ]; then
  echo "❌ sshd_config has errors — fix before reloading!"
  sudo sshd -t 2>&1  # shows exact error
  # Restore known-good config if you have a backup
  # cp /etc/ssh/sshd_config.bak /etc/ssh/sshd_config
  exit 1
fi

# Only reload if validation passed
sudo systemctl reload sshd
```

#### Ubuntu 24.04+ (systemd socket activation)

On Ubuntu 24.04, SSH uses `ssh.socket` (systemd socket activation). The socket unit listens on port 22 **directly** — changing `Port` in sshd_config has NO effect because the socket unit binds the port before sshd even starts. You must override `ssh.socket`.

**Diagnostic — check if socket activation is active:**
```bash
systemctl list-sockets | grep ssh
# → 0.0.0.0:22  ssh.socket  → indicates socket activation is active
sudo systemctl cat ssh.socket | grep ListenStream
# → "ListenStream=0.0.0.0:22"  — this is what controls the actual listening port
```

**Override procedure:**

```bash
# 1. Create a drop-in override for ssh.socket
sudo mkdir -p /etc/systemd/system/ssh.socket.d
sudo tee /etc/systemd/system/ssh.socket.d/port.conf << 'CONF'
[Socket]
# Clear the default Listens first (empty value resets)
ListenStream=
# Then set your new port
ListenStream=0.0.0.0:2222
ListenStream=[::]:2222
# Use FreeBind so sshd can bind before the network is fully up
FreeBind=yes
CONF

# 2. Also update sshd_config Port setting (used by sshd -t validation)
sudo sed -i 's/^#Port 22/Port 2222/' /etc/ssh/sshd_config
# OR if Port 2222 doesn't exist yet:
sudo sed -i 's/^#Port 22/Port 22/' /etc/ssh/sshd_config
echo "Port 2222" | sudo tee -a /etc/ssh/sshd_config

# 3. Validate sshd_config (always!)
sudo sshd -t

# 4. Apply socket + sshd changes
sudo systemctl daemon-reload
sudo systemctl restart ssh.socket
sudo systemctl restart ssh

# 5. Verify — should now listen on 2222 only
sudo ss -tlnp | grep ssh
```

**⚠️ Pitfall — Old port 22 still listening after config change:** If you used only `sshd_config` changes on Ubuntu 24.04, sshd will still listen on port 22 because the socket unit overrides it. The socket drop-in is mandatory.

**⚠️ Pitfall — Letting both ports listen during transition (safer rollout):**
```bash
sudo tee /etc/systemd/system/ssh.socket.d/port.conf << 'CONF'
[Socket]
ListenStream=
ListenStream=0.0.0.0:2222
ListenStream=[::]:2222
ListenStream=0.0.0.0:22
ListenStream=[::]:22
FreeBind=yes
CONF
```
Then remove port 22 from the drop-in once you've verified the new port works.

### 2. SSH Key-Only Auth (Transition from Password Auth)

**⚠️ CRITICAL: Ensure your SSH key is in authorized_keys BEFORE disabling password auth.** If you disable password auth without having a working key, you WILL be locked out.

```bash
# 1. Check if your public key is already authorized
grep -c 'opencode-bot\|your-key-name' ~/.ssh/authorized_keys
# If not found, add it:
cat ~/.ssh/id_ed25519.pub >> ~/.ssh/authorized_keys

# 2. TEST key auth works before disabling passwords
ssh -o PasswordAuthentication=no -o StrictHostKeyChecking=no -p 2222 root@localhost "echo '✅ Key auth works'"
# If this fails, fix your key setup first!

# 3. Disable password authentication
sed -i 's/^PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config

# 4. Validate sshd config (MANDATORY — prevents lockout!)
sshd -t || { echo '❌ Config error — aborting!'; exit 1; }

# 5. Restart SSH
systemctl restart ssh  # or sshd on older Ubuntu

# 6. Verify — key only, no password prompt
ssh -p 2222 localhost -o PreferredAuthentications=publickey "echo '✅ Allowed'"
ssh -p 2222 localhost -o PreferredAuthentications=password "echo '❌ Should be denied'" 2>&1 | grep -q "Permission denied" && echo '✅ Password auth blocked'
```

**⚠️ Pitfall — Testing on localhost vs remote:**
- Test locally FIRST (as shown above) before closing your remote session
- Open a SECOND terminal window and test from another machine before closing your current session
- Keep the old session alive until you've confirmed the new one works

### 3. UFW Firewall
```bash
ufw --force reset
ufw default deny incoming
ufw default allow outgoing
ufw allow 2222/tcp comment 'SSH new port'
ufw allow 80/tcp comment 'HTTP'
ufw allow 443/tcp comment 'HTTPS'
# Add any service-specific ports as needed
ufw --force enable
```

### 3b. UFW Rule Ordering (CRITICAL PITFALL)

**⚠️ UFW processes rules TOP-DOWN. If an ALLOW rule exists for a port, adding a DENY rule for the same port LATER in the list does NOT block it.** The first matching rule wins.

This is because UFW's ALLOW and DENY rules feed into different iptables chains processed at different priority levels. An ALLOW rule always takes precedence over a DENY rule for the same traffic if the ALLOW appears first.

**Correct approach — delete the ALLOW rule instead of adding a DENY:**
```bash
# ❌ WRONG — adding DENY after ALLOW does NOT block:
ufw allow 16202/tcp     # → port stays OPEN
ufw deny 16202/tcp      # → NO EFFECT (ALLOW wins)

# ✅ CORRECT — delete the ALLOW rule:
ufw delete allow 16202/tcp
```

**To check if a port is truly blocked after adding a DENY rule:**
```bash
# The port will STILL show as ALLOWED via `ufw status numbered` if the ALLOW rule
# exists before the DENY. Only delete the ALLOW rule ensures it's blocked.
# From another server:
timeout 3 bash -c "echo >/dev/tcp/<ip>/<port>" 2>/dev/null && echo "⚠️ STILL OPEN" || echo "✅ Blocked"
```

**Common ports to check after initial UFW setup:**
After the basic UFW setup, audit all remaining ALLOW IN rules and assess whether each one should stay:
- `16202/tcp` — 1Panel (admin panel, internal only → DELETE ALLOW)
- `8643/tcp` — Hermes Agent (internal → DELETE ALLOW)
- `19000/tcp, 19001/tcp` — Authentik (internal → DELETE ALLOW)
- `8191/tcp` — FlareSolverr (internal → DELETE ALLOW)
- `5001/tcp` — IPFS API (internal + rebind to localhost instead)
- `18789/tcp` — OpenClaw gateway (assess if external access needed)
- `5572/tcp, 5573/tcp` — rclone (internal only → DELETE ALLOW)

### 4. Blocking a Specific Host (Post-Deployment)

When you need to completely isolate a specific third-party or compromised host:

```bash
# Block ALL traffic FROM that host (inbound)
ufw deny from <IP_ADDRESS>

# Block ALL traffic TO that host (outbound) — bidirectional isolation
ufw deny out to <IP_ADDRESS>

# Optionally block specific ports too
ufw deny out to <IP_ADDRESS> port 22
ufw deny out to <IP_ADDRESS> port 2222
```

**Verification — confirm the block works:**
```bash
timeout 3 bash -c "echo >/dev/tcp/<IP>/<PORT>" 2>&1 && echo '❌ CONNECTED (block failed!)' || echo '✅ Blocked'
```

## 🕵️ Pre-block Investigation — Step 1: Service Fingerprinting

When you discover an unknown host on your subnet, identify what services it runs **before** deciding to block or interact:

```bash
# Quick service scan (top ports) — use SSH jump box if this server has blocked outbound
# This reveals the host's purpose (mail server, web hosting, custom app, etc.)
nmap -sV -T5 -p 21,22,25,53,80,110,143,443,465,587,993,995,2222,3306,5432,8080,8443,9000 \
  <IP_ADDRESS> 2>&1

# Key services to look for:
#   Port 25/465/587 + 110/143/993 = MAIL SERVER (Postfix + Dovecot)
#   Port 80/443 + 21 + 53 = WEB/DNS HOSTING (cPanel-like)
#   Port 22 + 2222 (mod_sftp) = CUSTOM SSH SETUP
#   Port 3306/5432 = DATABASE exposed (dangerous)
```

**⚠️ Pitfall — nmap times out on firewalled hosts:** If a host has its own firewall, nmap -p- or large port ranges will hang. Always start with `-T5 --top-ports 100` and increase scope only if responsive. Use `-Pn` if the host doesn't respond to ping but you know it's up.

## 🔍 Pre-block Investigation — Step 2: Connection & Service Audit

Check for ANY past or present connection between your services and the target IP:

```bash
# ══════════════════════════════════════════════════
# 1. ACTIVE NETWORK CONNECTIONS
# ══════════════════════════════════════════════════
# Current active connections to/from the host
ss -tpn | grep <IP>
ss -tlnp | grep <IP>

# ══════════════════════════════════════════════════
# 2. SSH & AUTH LOGS — PAST ACCESS
# ══════════════════════════════════════════════════
# SSH login attempts (success/failure) — ALL rotated logs
zgrep "<IP>" /var/log/auth.log* 2>/dev/null | tail -20

# Successful logins from this host
last | grep "<IP>" || echo 'No successful logins'
lastb | grep "<IP>" || echo 'No failed logins'
lastlog | grep "<IP>" || echo 'No lastlog entries'

# fail2ban hits from this IP
zgrep "<IP>" /var/log/fail2ban.log* 2>/dev/null | tail -10

# ══════════════════════════════════════════════════
# 3. WEB SERVER LOGS
# ══════════════════════════════════════════════════
# Caddy access logs
grep "<IP>" /var/log/caddy* 2>/dev/null | tail -10
journalctl -u caddy --no-pager 2>/dev/null | grep "<IP>" | tail -10

# Nginx logs (if present)
grep "<IP>" /var/log/nginx/access.log /var/log/nginx/error.log 2>/dev/null | tail -10

# ══════════════════════════════════════════════════
# 4. DOCKER SERVICE LOGS — CHECK EACH CONTAINER
# ══════════════════════════════════════════════════
docker ps --format '{{.Names}}' 2>/dev/null | while read name; do
  hits=$(docker logs "$name" --tail 200 2>/dev/null | grep "<IP>" | tail -5)
  if [ -n "$hits" ]; then
    echo "⚠️  $name — found connections to <IP>:"
    echo "$hits"
  fi
done

# Or check specific known containers individually:
docker logs <container-name> --tail 100 2>/dev/null | grep "<IP>" | tail -10 || echo "No hits"

# ══════════════════════════════════════════════════
# 5. KNOWN PEER-TO-PEER / MESH SERVICES
# ══════════════════════════════════════════════════
# Syncthing (P2P sync — may have connected to the host)
grep "<IP>" /var/log/syncthing* 2>/dev/null | tail -5

# rclone config — check for remote pointing at this host
rclone config show 2>/dev/null | grep -i "<IP\|host" | head -10

# AnyDesk logs
grep "<IP>" /var/log/anydesk* 2>/dev/null | tail -5

# ══════════════════════════════════════════════════
# 6. SYSTEM-LEVEL REFERENCES
# ══════════════════════════════════════════════════
# Config files, systemd services, cron jobs referencing this host
grep -r "<IP>" /etc/systemd/ ~/.ssh/ /etc/cron* /var/spool/cron/ 2>/dev/null

# Docker containers referencing this host
docker inspect $(docker ps -q) 2>/dev/null | grep "<IP>" || echo 'No Docker refs'

# SMTP/Postfix mail logs
grep "<IP>" /var/log/mail.log /var/log/mail.err 2>/dev/null | tail -10

# /etc/hosts
grep "<IP>" /etc/hosts || echo 'Not in hosts file'

# ══════════════════════════════════════════════════
# 7. KNOWN HOSTS & SSH CONFIG
# ══════════════════════════════════════════════════
grep "<IP>" ~/.ssh/known_hosts ~/.ssh/known_hosts.old 2>/dev/null
grep "<IP>" ~/.ssh/config 2>/dev/null

# ══════════════════════════════════════════════════
# 8. ALL LISTENING PORTS (for awareness)
# ══════════════════════════════════════════════════
ss -tlnp | grep -v "127.0.0.1\|::1:" | grep LISTEN
```

**⚠️ Pitfall — auth.log shows "243.220" matches even when 185.55.243.220 is absent:**
Always grep the FULL IP (`185.55.243.220`) not just the last octet + subnet (`243.220`). The partial match hits hundreds of false positives (timestamps like `22:05:20`, unrelated IPs like `221.229.218.50`, line numbers containing `220`).

**⚠️ Pitfall — null result from zgrep on rotated logs:**
`zgrep` returns exit code 0 (success) but empty output when the pattern doesn't match compressed files. Use `zgrep -c` to confirm: count 0 = no matches, count >0 = hits (then run without `-c` to see them).

**⚠️ Pitfall — UFW does NOT affect Tailscale traffic.** UFW rules only apply to physical network interfaces (eth0, ens3, etc.), not to `tailscale0`. If the host is also on your Tailscale network, you must additionally block via `tailscale status` and `tailscale down` the peer, or configure ACLs in the Tailscale admin console.

### 5. fail2ban Setup
```bash
cat > /etc/fail2ban/jail.local << 'EOF'
[DEFAULT]
bantime = 1h
findtime = 10m
maxretry = 5

[sshd]
enabled = true
port = 2222
logpath = %(sshd_log)s
backend = %(sshd_backend)s
EOF

systemctl restart fail2ban
```

### 6. Security Updates
```bash
# Install unattended-upgrades for automatic security patches
apt install -y unattended-upgrades

# Configure automatic updates (non-interactive via direct config file)
cat > /etc/apt/apt.conf.d/20auto-upgrades << 'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Download-Upgradeable-Packages "1";
APT::Periodic::AutocleanInterval "7";
APT::Periodic::Unattended-Upgrade "1";
EOF

# Verify service is running
systemctl status unattended-upgrades

# Apply current updates
apt update && apt upgrade -y

# ⚠️ Check specifically for docker-ce updates separately:
# docker-ce updates sometimes trail behind ubuntu repos
docker version 2>/dev/null | grep -E "Version|Server:"
apt list --upgradable 2>/dev/null | grep -E "docker|containerd"
# If docker-ce has updates: apt install --only-upgrade docker-ce containerd.io -y
```

### 7. Install CAI (Cybersecurity AI)
```bash
# CAI pulls many dependencies (litellm, etc.) — can take 2-10 minutes
# On low-RAM servers (<2GB), pip install can take 5+ minutes and 120s timeout is not enough
# Use background mode with notify_on_complete=True and timeout=600

# ⚠️ Use sudo for /opt/ directory (venv can't create dirs there as non-root)
sudo python3 -m venv /opt/cai-env
sudo /opt/cai-env/bin/pip install cai-framework -q
sudo ln -sf /opt/cai-env/bin/cai /usr/local/bin/cai

# ⚠️ Background install pattern (recommended — avoids timeout):
# terminal(background=True, notify_on_complete=True, timeout=600,
#   command="sudo python3 -m venv /opt/cai-env && sudo /opt/cai-env/bin/pip install cai-framework -q && sudo ln -sf /opt/cai-env/bin/cai /usr/local/bin/cai && echo 'DONE'")

# ✅ Verification — do NOT use `cai --version` over SSH!
#    CAI tries to read from stdin (interactive readline) and throws:
#    "EOFError: EOF when reading a line" when there's no TTY
#    Use this instead:
/opt/cai-env/bin/python -c "import cai; print('CAI', getattr(cai, '__version__', 'installed OK'))"
```

### 8. Cleanup — Remove Old SSH Port

**Ubuntu ≤ 22.04:**
```bash
sudo sed -i '/^Port 22$/d' /etc/ssh/sshd_config
sudo systemctl reload sshd
```

**Ubuntu 24.04+ (socket activation):**
```bash
# Remove the old Port 22 from the socket drop-in
sudo tee /etc/systemd/system/ssh.socket.d/port.conf << 'CONF'
[Socket]
ListenStream=
ListenStream=0.0.0.0:2222
ListenStream=[::]:2222
FreeBind=yes
CONF
sudo systemctl daemon-reload
sudo systemctl restart ssh.socket
# Also clean up sshd_config if Port 22 was added there
sudo sed -i '/^Port 22$/d' /etc/ssh/sshd_config
sudo systemctl restart ssh
# Verify
sudo ss -tlnp | grep ssh
```

### 7. Swap Setup (if missing)

**Swap sizing guidance (based on actual RAM):**

| Server RAM | Swap Size | Scenario |
|-----------|-----------|----------|
| 2 GB | **4 GB** | Light VPS (VPS3 type), monitoring only |
| 8-16 GB | **8 GB** | General-purpose app server |
| 16+ GB with Docker heavy workloads | **32 GB** | Multi-service server (Sentry, Kafka clusters) |

```bash
# Determine appropriate swap size
# For a 2GB RAM VPS:
# sudo fallocate -l 4G /swapfile
# For a 15GB server with Docker:
# sudo fallocate -l 8G /swapfile
# For a 23GB server with heavy workloads:
# sudo fallocate -l 32G /swapfile

# If old swap exists, remove first:
sudo swapoff -a 2>/dev/null
sudo rm -f /swapfile 2>/dev/null

# Create new swap
sudo fallocate -l <SIZE>G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile

# Make persistent
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
echo 'vm.swappiness=30' | sudo tee /etc/sysctl.d/99-swap.conf
sudo sysctl -p /etc/sysctl.d/99-swap.conf
```

## Important
- Tell the user: `ssh user@IP -p 2222` from now on
- Check fail2ban status: `fail2ban-client status sshd`
- Check UFW status: `ufw status verbose`
- Warn user about the SSH port change before completing

## 🔴 SSH Config Crash Recovery

**Scenario:** You edited `/etc/ssh/sshd_config`, reloaded sshd, and the daemon crashed. Now both old and new ports refuse connections.

**Root cause:** `sudo sshd -t` was not run before reloading. A syntax error (e.g. "unsupported option 'noPort'" from corrupted sed operation) kills sshd.

**Prevention — ALWAYS validate before reload:**
```bash
sudo sshd -t            # OK → prints nothing, exit 0; FAIL → prints error + exit 1
# ONLY THEN:
sudo systemctl reload ssh  # or sshd (check OS version)
```

**If already locked out:**
1. **Hosting provider web panel** → VPS console / VNC / KVM access → edit `/etc/ssh/sshd_config` and fix the error
2. **Out-of-band serial console** (OVH, Hetzner, Layer7) → reboot into rescue mode
3. **If server still has running sshd PIDs** (from `systemctl status ssh` showing "remains running") → wait 30s and retry; the old process may still accept connections temporarily
4. **❌ Tailscale does NOT help** if sshd is completely down — `tailscale ssh` and `ssh` via Tailscale IP both forward to the local sshd on port 22, which is the same daemon that crashed. Tailscale only bypasses UFW, not the sshd process itself.
5. **Check open ports** from another server: `timeout 3 bash -c "echo >/dev/tcp/<ip>/<port>" 2>/dev/null && echo OPEN` — if port 80/443 are still up, the server is running but sshd is dead.

**Common error patterns from corrupted sshd_config:**
- `Unsupported option "noPort"` — sed produced garbage from a bad replacement pattern
- `Bad SSH2 cipher spec` — copy-paste artifact from documentation
- `Missing privilege separation directory` — /var/empty/sshd doesn't exist (rare, but happens on minimal images)

**Recovery command when console access is available:**
```bash
# View the syntax error
sshd -t

# Fix common errors:
# If "noPort" appears — delete that line
grep -n "noPort" /etc/ssh/sshd_config
sed -i '/noPort/d' /etc/ssh/sshd_config

# If Port directive is duplicated/malformed — show all Port lines
grep -n "^Port\|^#Port" /etc/ssh/sshd_config

# Fix specific line by number (e.g., line 124)
sed -i '124d' /etc/ssh/sshd_config

# ALWAYS make a backup before editing
cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak

# Check syntax and restart
sshd -t && systemctl start ssh  # or sshd (check OS version)

# On Ubuntu 24.04+ (socket activation), also restart the socket unit:
# systemctl restart ssh.socket
```

**🔑 Minimal recovery (VNC console, no copy-paste):**

When you're in a VNC/KVM console with no copy-paste (복붙 안 됨), every character counts. Run `sshd -t` first to get the exact error and line number.

**Best — delete only the bad line by number (preserves all config, 1 line to type):**
```bash
# sshd -t gave "line 124: unsupported option 'noPort'" → delete line 124
cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak && sed -i '124d' /etc/ssh/sshd_config && systemctl restart ssh
```
This is the SHORTEST command to type (one line) when 복붙 불가. It preserves ALL existing SSH settings (Port 2222, PasswordAuthentication, etc.). Only the single bad line is removed.

**Fallback — nuclear option (if line number is unknown or line-number deletion didn't work):**
```bash
# 3 short lines — type by hand when 복붙 불가:
cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak
echo "Port 2222" > /etc/ssh/sshd_config
systemctl restart ssh  # or sshd (check OS)
```
This nukes the broken config and writes a minimal working one. Loses all other settings (PasswordAuthentication, etc.) — only use when the line-number approach won't work.

## Optional: Enable SSH Password Authentication

Some environments (VPS3 with `ubuntu` user, or Windows SSH clients) require password auth:

```bash
# Enable password auth
sudo sed -i 's/^PasswordAuthentication no/PasswordAuthentication yes/' /etc/ssh/sshd_config
# Clean up duplicate lines if they accumulated from past edits
# Keep only ONE PasswordAuthentication line
grep -n "^PasswordAuthentication" /etc/ssh/sshd_config
# Reload
sudo systemctl reload ssh  # or sshd
```

**⚠️ Security note:** Only enable password auth when user explicitly requests it and understands the risk. Pair with fail2ban to mitigate brute force attacks.

## User SSH Key Creation & Distribution

When the user needs SSH access but has NO keys on their machine:

### Workflow

1. **Generate a keypair for the user** on the control server:
   ```bash
   ssh-keygen -t ed25519 -C "macbook-user" -f /tmp/user_ssh_key -N ""
   # Public key: /tmp/user_ssh_key.pub
   # Private key: /tmp/user_ssh_key
   ```

2. **Distribute the public key** to ALL target servers' authorized_keys:
   ```bash
   KEY=$(cat /tmp/user_ssh_key.pub)
   for TARGET in "root@100.92.78.41:2222" "root@100.116.169.93:2222" "ubuntu@100.87.68.4:2222"; do
     USER_HOST="${TARGET%@*}"
     IP_PORT="${TARGET#*@}"
     HOST="${IP_PORT%:*}"
     PORT="${IP_PORT#*:}"
     ssh -p $PORT -o StrictHostKeyChecking=no "$USER_HOST@$HOST" \
       "echo '$KEY' >> ~/.ssh/authorized_keys && echo '✅ $HOST done'" 2>&1
   done
   ```

3. **Delete the temporary key from the control server** after distribution:
   ```bash
   rm -f /tmp/user_ssh_key /tmp/user_ssh_key.pub
   ```

4. **Deliver the private key** to the user via the messaging platform (use `MEDIA:` path to send as file attachment).

5. **Provide exact SSH command or SSH config snippet** so the user can connect immediately:
   ```bash
   # User-side setup:
   mv ~/Downloads/user_ssh_key ~/.ssh/id_ed25519_mac
   chmod 600 ~/.ssh/id_ed25519_mac

   # SSH config (one block per server):
   Host privseai
       HostName 100.92.78.41   # Prefer Tailscale IP if available
       Port 2222
       User root
       IdentityFile ~/.ssh/id_ed25519_mac
   ```

### ⚠️ Security Warning

- **Private keys sent over messaging platforms are inherently less secure** than generating them locally. Always warn the user to replace the key after first use.
- Delete the private key from the control server immediately after delivery.
- Consider using Tailscale (`tailscale up` on user's machine) as a more secure alternative — it bypasses public internet entirely.

### Known Hosts & SSH Config Delivery

After distribution, provide the user with a ready-to-paste SSH config block:
- Use **Tailscale IPs** (100.x.x.x) first — they bypass UFW and work even when public IPs timeout
- Fall back to public IPs if Tailscale is not available
- Set `StrictHostKeyChecking no` for first-time connections if the server's host key is unknown

### Additional Hardening Parameters

Beyond the basic settings, apply these for defense-in-depth on any server:

```bash
# Add to /etc/ssh/sshd_config (or verify they exist):
cat >> /etc/ssh/sshd_config << 'HARDEN'

# Authentication hardening
MaxAuthTries 3
MaxSessions 5
LoginGraceTime 30
KbdInteractiveAuthentication no
UsePAM yes

# Crypto hardening — modern strong algorithms only
KexAlgorithms sntrup761x25519-sha512@openssh.com,curve25519-sha256,curve25519-sha256@libssh.org,diffie-hellman-group16-sha512,diffie-hellman-group18-sha512
Ciphers chacha20-poly1305@openssh.com,aes256-gcm@openssh.com,aes128-gcm@openssh.com
MACs hmac-sha2-256-etm@openssh.com,hmac-sha2-512-etm@openssh.com,umac-128-etm@openssh.com

# Access control
AllowUsers root hermes privuser
AuthenticationMethods publickey

# Disable risky features
X11Forwarding no
AllowStreamLocalForwarding no
PermitTunnel no

# Verbose logging for audit
LogLevel VERBOSE
HARDEN

# Validate and apply
sshd -t && systemctl restart ssh.socket ssh.service
```

**Why `UsePAM yes` matters:** With `UsePAM no`, PAM account management (password expiry, lockout, session logging) is completely bypassed. SSH still works with keys, but PAM-based access controls and audit logging are disabled. Many cloud images set `UsePAM no` to simplify first-boot, but this should be flipped to `yes` for production.

**⚠️ Pitfall — `KbdInteractiveAuthentication` and `UsePAM`:**
- `KbdInteractiveAuthentication yes` + `UsePAM no` = **dead configuration** — keyboard-interactive auth requires PAM to work. If you see `KbdInteractiveAuthentication yes` followed by `UsePAM no`, the KbdInteractive setting is silently ignored. Always disable KbdInteractive when using key-only auth.
- `KbdInteractiveAuthentication yes` + `UsePAM yes` + `PasswordAuthentication no` = **may still allow password login** through PAM's keyboard-interactive path. To fully disable password-based login, set both `PasswordAuthentication no` AND `KbdInteractiveAuthentication no`.

**⚠️ Pitfall — Conflicting `sshd_config.d/` files (Ubuntu 24.04+):**
Ubuntu's cloud images ship TWO override files in `/etc/ssh/sshd_config.d/`:
```bash
50-cloud-init.conf: PasswordAuthentication yes   ← may exist
60-cloudimg-settings.conf: PasswordAuthentication no  ← may exist
```
These are included AFTER the main sshd_config. The LAST file loaded by alphabetical order wins! This means:
- `60-cloudimg-settings.conf` overrides `50-cloud-init.conf` (60 > 50)
- If `50-cloud-init.conf` says `PasswordAuthentication yes` but main cfg says `no`, the main cfg wins BUT `60-cloudimg-settings.conf` also says `no`, so final = no ✅
- **BUT if only `50-cloud-init.conf` exists** (no `60-cloudimg-settings.conf`), `PasswordAuthentication yes` becomes the effective setting, OVERRIDING your main sshd_config!

**Fix:** Remove `50-cloud-init.conf` entirely (since your main sshd_config already sets `PasswordAuthentication no`):
```bash
rm /etc/ssh/sshd_config.d/50-cloud-init.conf
systemctl restart ssh.socket ssh.service
```

Always verify effective config:
```bash
sshd -T | grep -E "passwordauthentication|usepam|kbdinteractive"
```

**⚠️ Pitfall — Restart sequence on Ubuntu 24.04+ (systemd socket activation):**
On systems with socket activation, the socket unit (`ssh.socket`) binds the port, NOT sshd directly. Restart ONLY `ssh.service` and the socket keeps listening — sshd reconnects to the existing socket. BUT if you change the `Port` directive, you MUST restart the socket too:
```bash
systemctl restart ssh.socket ssh.service
# NOT just: systemctl restart ssh  ← Port change won't take effect!
```
Always verify with `ss -tlnp | grep ssh` after restarting.

## 🔴 SSH Config Crash Recovery (absorbed from ssh-recovery)

**Scenario:** You edited `/etc/ssh/sshd_config`, reloaded sshd, and the daemon crashed. Now both old and new ports refuse connections.

**Root cause:** `sudo sshd -t` was not run before reloading. A syntax error kills sshd.

### Client-Side Diagnosis (when you don't have console/VNC access)

#### 1. Confirm server is alive
```bash
ping -c 2 -W 3 <ip>
```

#### 2. Get verbose SSH error
```bash
ssh -vvv -o ConnectTimeout=10 user@host "echo connected" 2>&1 | tail -30
```
Look for:
- `Connection timed out` → port not reachable (firewall, wrong port)
- `Connection refused` → port reachable but nothing listening (SSHD not running)
- `Permission denied (publickey)` → port works, key problem

#### 3. Scan for alternative SSH ports
```bash
for port in 2222 22222 2022 2200 9922 443 8443 44422; do
  timeout 3 bash -c "echo >/dev/tcp/<ip>/$port" 2>/dev/null && echo "Port $port is OPEN" || true
done
```

#### 4. Check systemd socket activation (Ubuntu 24.04+)
```bash
systemctl list-sockets | grep ssh
```
Ubuntu 24.04 uses `ssh.socket` — the socket listens on the port, NOT sshd directly. Port changes need socket overrides.

### Recovery via VNC/Console

```bash
# 1. Test config
sshd -t
# 2. Remove specific bad line (adjust line number)
sed -i '124d' /etc/ssh/sshd_config
# 3. Restart
systemctl restart sshd
# 4. Verify
ss -tlnp | grep ssh
```

Also see `references/server-inventory.md` for server-specific IPs, port numbers, and key fingerprints.

### Optional: Bind Exposed Services to localhost

Some services bind to `0.0.0.0` by default, exposing their API to the public internet unnecessarily. After confirming they don't need external access, rebind them to `127.0.0.1`.

### IPFS API / Gateway
```bash
# Bind API and Gateway to localhost only
ipfs config Addresses.API /ip4/127.0.0.1/tcp/5001
ipfs config Addresses.Gateway /ip4/127.0.0.1/tcp/8082
systemctl restart ipfs
# Also add UFW deny as defense-in-depth
ufw deny 5001/tcp
ufw deny 8082/tcp
```

### Identifying Other `0.0.0.0` Services
```bash
# Find all services listening on all interfaces (publicly accessible)
ss -tlnp | grep "0.0.0.0:" | grep -v "127.0.0.1:" | grep -E "^LISTEN"
# For each entry, determine if it should be public:
#   • 80, 443 — public web (normal)
#   • 22, 2222 — SSH (assess need)
#   • Everything else — likely should be bound to 127.0.0.1 or behind a reverse proxy
```

If a Docker container binds to `0.0.0.0`, change its docker-compose.yml port mapping from `"0.0.0.0:PORT:PORT"` to `"127.0.0.1:PORT:PORT"` and restart the container.

## User Preference: Korean Environment

This environment uses Korean for all communication. All responses, explanations, and SSH config comments should be in Korean unless the user explicitly switches languages. The user prefers:
- Short, action-oriented responses with emoji status indicators (✅ ❌ 🚀)
- Verification steps shown after each change
- Clear labeling: "our server" vs "third-party server" — never confuse the two
- Table-formatted data for service status comparisons

## Multi-Server Automation

### SSH Key Propagation

When hardening multiple servers from a control node, propagate the control node's SSH key:

```bash
# 1. Identify which key to propagate
CONTROL_KEY=$(cat ~/.ssh/id_ed25519.pub)
echo "🔑 Key: $CONTROL_KEY"

# 2. For each target server, check if key exists, add if not
for TARGET in "root@100.116.169.93:2222" "root@185.55.243.225:2222"; do
  IP_PORT="${TARGET#*@}"
  HOST="${IP_PORT%:*}"
  PORT="${IP_PORT#*:}"
  
  echo "==> $TARGET"
  
  # Check if key already exists
  KEY_EXISTS=$(ssh -p $PORT -o StrictHostKeyChecking=no -o PasswordAuthentication=no \
    root@$HOST "grep -c 'opencode-bot' ~/.ssh/authorized_keys 2>/dev/null || echo 0")
  
  if [ "$KEY_EXISTS" = "0" ]; then
    echo "  → Adding key..."
    cat ~/.ssh/id_ed25519.pub | ssh -p $PORT root@$HOST \
      "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
    echo "  ✅ Key added"
  else
    echo "  ✅ Key already present"
  fi
  
  # 3. Also harden the target if needed (repeat steps 1-3 per server)
done
```

**⚠️ Pitfall — sequential vs parallel:** Hardening changes SSH config — always do one server at a time and verify connectivity before moving to the next. If you lock yourself out of server A, you don't want to also lose access to servers B and C.

**⚠️ Pitfall — known hosts accumulation:** After propagating keys to many servers, `~/.ssh/known_hosts` accumulates entries for every target at every IP+port combination. This is expected but be aware of stale entries if IPs change.

**⚠️ Pitfall — opencode-bot vs other keys:** This environment uses 'opencode-bot' as the agent SSH key identifier. When checking for key presence, grep for this exact label to distinguish it from user's personal keys (e.g. 'test@kommau', 'korau@windows').

When hardening multiple servers (e.g., a 3-server cluster), use a batch pattern:

```bash
# Define servers: [label]=[user@host:port:method]
# method=key (SSH key), method=pass (password)

# Example:
SERVERS=(
  "225=root@100.92.78.41:2222:key"
  "110=root@100.116.169.93:22:key"
  "15=ubuntu@100.87.68.4:22:pass"
)

# For key-based servers:
for entry in "${SERVERS[@]}"; do
  label="${entry%%=*}"
  creds="${entry#*=}"
  user="${creds%%@*}"
  host="${creds#*@}"
  host="${host%%:*}"
  ssh -o StrictHostKeyChecking=no "$user@$host" "hostname && uptime"
done

# For password-based servers (requires sshpass):
sshpass -p 'PASSWORD' ssh -o StrictHostKeyChecking=no ubuntu@100.87.68.4 "hostname"
```

⚠️ **sshpass is not installed by default.** Install on control server:
```bash
apt install -y sshpass
```

## Reference Files

- `references/third-party-host-case-study.md` — Real-world case study: discovering `biels03.bielsconsultancy.co.uk` on the same subnet, service fingerprinting via nmap, bidirectional UFW blocking, and comprehensive service connection audit.
| `references/multi-server-intrusion-check.md` — Quick intrusion detection checklist for multi-server environments: port scanning, SSH config audit, brute force analysis, user/process/systemd audit, Docker container review, and aggregated findings report.
| `references/password-change-forensics.md` — Password change forensic investigation methodology: `chpasswd` vs `passwd` distinction, tty1 console forensics, cloud-init confounder detection, bash_history typo analysis, shadow timestamp interpretation, and a real-world case study from the 225 server intrusion.

## Verification
```bash
ufw status verbose
fail2ban-client status sshd
free -h | grep Swap
/opt/cai-env/bin/python -c "import cai; print('CAI OK')"
```

### 🔍 Password Change Forensic Investigation

Investigate **who changed a root password** on a Linux server and **by what method**. This covers two scenarios:
1. **Normal** — `passwd` command during cloud-init, first-boot setup, or admin action
2. **Malicious** — `chpasswd` (bulk non-interactive) used by an intruder, often via KVM console or single-user mode

#### Core Signal — chpasswd vs passwd

| Log Entry | Method | Interpretation |
|---|---|---|
| `passwd[N]: password for 'root' changed by 'root'` | `passwd` (interactive) | Normal admin use OR automated cloud-init. Check timestamp context — if it runs within 30s of boot (`00:29:53`), it's cloud-init |
| `chpasswd[N]: pam_unix(chpasswd:chauthtok): password changed for root` | `chpasswd` (bulk) | **SUSPICIOUS** — `chpasswd` reads from stdin (`echo "root:new" \| chpasswd`). Used by scripts, recovery mode, or intruders. Requires NO interactive session |

#### Investigation Steps

**Step 1 — Find all password change events:**
```bash
grep -iE "passwd:|password changed|chpasswd|shadow" /var/log/auth.log*
```

**Step 2 — Check if cloud-init is the confounder (normal automated password set):**
```bash
cat /var/lib/cloud/instance/user-data.txt 2>/dev/null | grep -A2 "password:\|chpasswd"
# If password: $5$...hash... + chpasswd: expire: False → cloud-init set it
```

**Step 3 — Determine access path (SSH vs console vs script):**
```bash
# SSH logins at the time — if NONE, the change came from console/boot
journalctl -u sshd --no-pager 2>/dev/null | grep "Accepted" | grep -E "HH:MM"
# tty1 console login attempts (physical/KVM)
grep "tty1\|console" /var/log/auth.log* | grep -v "FAILED\|failure"
# Full login history
last && lastb
```

**Step 4 — Trace the process that ran the password command:**
```bash
journalctl _PID=<PID> --no-pager 2>/dev/null
```

**Step 5 — Examine shadow file timestamps (high-precision change timeline):**
```bash
stat /etc/shadow /etc/shadow-
# /etc/shadow-  ← backup created BEFORE change
# /etc/shadow   ← current file (Modify time = last change)
# Compare both timestamps to detect MULTIPLE changes
```

**Step 6 — Analyze bash_history for anomalous patterns (typo forensics):**
```bash
cat /root/.bash_history
# Look for: repeated reboot commands, "rebbot" typos, Ollama pulls, unusual tools
# NOTE: no timestamps unless HISTTIMEFORMAT is set
```

**Step 7 — Check Tailscale SSH blindspot:**
```bash
tailscale status  # who's on the tailnet? ssh=true enabled?
# Tailscale SSH bypasses auth.log completely!
```

**Step 8 — Verify if single-user/recovery mode was used:**
```bash
journalctl -b -1 --no-pager 2>/dev/null | grep -i "single\|rescue\|emergency\|recovery\|maintenance"
cat /etc/default/grub  # GRUB_TIMEOUT=0 makes it hard but possible
# KVM/QEMU = VPS has hosting provider KVM console access
```

**Step 9 — Check SSH authorized_keys for suspicious additions:**
```bash
cat /root/.ssh/authorized_keys
```

**Step 10 — Cross-reference Docker, PM2, and systemd for automated password scripts:**
```bash
grep -r "chpasswd\|passwd\|usermod -p" /etc/systemd/ /etc/cron* 2>/dev/null
```

#### Real-World Timeline Example (from case study)

| UTC Time | Event | Analysis |
|----------|-------|----------|
| `00:29:42` | System boot | Second reboot in chain |
| `00:29:53` | `passwd[871]: password changed by root` | ⚪ Cloud-init (normal) |
| `00:33:00` | tty1 login FAILED (root) | 🚨 Someone at console, wrong password |
| `00:34:30` | tty1 login FAILED (UNKNOWN) | 🚨 Different username tried |
| `00:35:20` | `chpasswd[11230]: password changed for root` | 🔴 **INTRUSION** |
| `00:40:59` | tty1 login SUCCESS (root) | 🔴 Attacker logged in with new password |

**Key forensic patterns:**
- `passwd` at `+11s` post-boot = **cloud-init** (normal)
- `chpasswd` AFTER failed console logins = **intruder recovery** (malicious)
- `rebbot` typo appearing 3× in bash_history = **visual signature** of the intruder's session
- KVM/QEMU hypervisor = **hosting provider's KVM console** is the likely access path

#### Pitfalls

- ⚠️ **cloud-init is the #1 confounder** — Always check user-data.txt before accusing anyone
- ⚠️ **bash_history has NO timestamps** by default — Cross-reference with auth.log
- ⚠️ **Tailscale SSH is invisible** in auth.log — No sshd logs at all
- ⚠️ **GRUB_TIMEOUT=0 ≠ impossible** — A determined attacker at the console can still invoke GRUB
- ⚠️ **`rebbot` typo signal** — 3× repetition is a distinctive visual signature in bash_history

### ⚠️ Cloud-Init Host Key Regeneration — Client Detection & Fix

**Problem:** Cloud-init regenerates SSH host keys on every boot (or first boot). This causes clients that connected before the reboot to get `REMOTE HOST IDENTIFICATION HAS CHANGED` errors.

**Detection — check if keys changed since last boot:**
```bash
# Check host key fingerprints
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
# Compare against what ~/.ssh/known_hosts has for this server

# Check if cloud-init regenerated keys at boot
journalctl -u cloud-init 2>/dev/null | grep -i "generating.*key"
# → "Generating public/private ed25519 key pair" means keys were REGENERATED
```

**Fix on the client side (the machine that SSHes in):**
```bash
# Remove old host key for this server
ssh-keygen -R "[hostname]:port"
# Example for privseai on port 2222:
ssh-keygen -R "[privseai.com]:2222"
ssh-keygen -R "[100.92.78.41]:2222"
```

**Fix on the server side (prevent future regeneration):**
```bash
# Check if cloud-init is configured to regenerate keys
grep -i "ssh_keygen\|ssh_keys\|regenerate" /etc/cloud/cloud.cfg
# → if "ssh_keys" is in cloud_init_modules, it regenerates on every boot

# To disable: add to /etc/cloud/cloud.cfg.d/99-fix-sshd.cfg:
#   ssh_deletekeys: false
# This stops cloud-init from deleting and regenerating host keys
```

**⚠️ Pitfall — Host key regeneration confuses fail2ban monitoring:** Some fail2ban configurations key off sshd logs. If the host key changes AND your known_hosts is outdated, the client-side error message may look like a MITM attack warning, not an SSH auth failure. Rule out host key mismatch before investigating actual intrusion.

## 🔬 Probe: Log Review for Unauthorized Access

After hardening, check for evidence of past unauthorized access:

```bash
# 1. Failed login attempts from suspicious IPs
zgrep "Failed password" /var/log/auth.log* | awk '{print $11}' | sort | uniq -c | sort -rn | head -20

# 2. Successful logins from unexpected IPs
zgrep "Accepted" /var/log/auth.log* | grep -v "localhost\|127.0.0.1\|::1" | awk '{print $11}' | sort | uniq -c | sort -rn | head -20

# 3. Check fail2ban for repeat offenders
fail2ban-client status sshd 2>/dev/null | grep "Banned IP list" -A20

# 4. currently banned IPs
fail2ban-client banned 2>/dev/null || echo "fail2ban banned list N/A"

# 5. Check for brute force patterns — same IP hitting many usernames
zgrep "Invalid user" /var/log/auth.log* | awk '{print $10}' | sort | uniq -c | sort -rn | head -10
zgrep "Invalid user" /var/log/auth.log* | awk '{print $NF}' | sort | uniq -c | sort -rn | head -10
```

**⚠️ Pitfall — log rotation:** auth.log rotates weekly. Check ALL rotated files (`.log.2.gz`, `.log.3.gz`, `.log.4.gz`) with `zgrep` for complete coverage.

**⚠️ Pitfall — 185.55.243.x subnet noise:** IPs in the same /24 subnet (e.g. 185.55.243.x) appear in auth.log from normal internal traffic AND potentially from attackers. Always verify by checking hostname resolution and cross-reference with known server IPs before flagging as malicious.
