# Quick Infrastructure Security Scan

Bridge between code-level SAST/DAST (mythos-agent) and server-level security auditing. Run this BEFORE or ALONGSIDE mythos-agent scan to get the full picture.

## 3-Minute Server Security Scan

```bash
# ═══════════════════════════════════════════════════
# 0. TAILSCALE SECURITY CHECK (new — added from forensics case)
# ═══════════════════════════════════════════════════
# Check if Tailscale SSH is enabled on this node — this is a BLIND SPOT in auth.log
tailscale status --json 2>/dev/null | python3 -c "
import json,sys
d=json.load(sys.stdin)
s=d.get('Self',{})
ssh=s.get('CapMap',{}).get('ssh',{}).get('enabled',False)
print(f'Tailscale SSH: {\"🔴 ENABLED\" if ssh else \"✅ disabled\"}')
print(f'Nodes: {len(d.get(\"Peer\",[]))}')
acl_exists=__import__(\"os\").path.exists('/var/lib/tailscale/acl.json')
locked=__import__(\"os\").path.exists('/var/lib/tailscale/lock.key')
print(f'ACL file: {\"✅ present\" if acl_exists else \"⚠️ none (default allow-all)\"}')
print(f'Tailnet Lock: {\"🔒 on\" if locked else \"⚪ off\"}')
" 2>/dev/null || echo "⚠️ Tailscale not installed"
# 🔴 Tailscale SSH enabled = ANY trusted tailnet device can SSH without auth.log trace

# ═══════════════════════════════════════════════════
# 1. LISTENING PORTS (external-facing)
# ═══════════════════════════════════════════════════
ss -tlnp | grep -E "0.0.0.0:|:::" | sort
# Any service on 0.0.0.0:PORT is accessible from ANY network interface.
# 127.0.0.1:PORT = localhost-only (safe)
# 
# 🔴 DANGER services if on 0.0.0.0:
#   - IPFS API (5001) — full node control without auth
#   - FlareSolverr (8191) — proxy service
#   - Authentik (19000/19001) — identity provider
#   - Hermes Agent (8643) — agent gateway
#   - LiveKit (7880-7882) — WebRTC signaling
#   - Redis (6379) — database, often without auth
#   - Docker API (2375) — full host compromise

# ═══════════════════════════════════════════════════
# 2. UFW / FIREWALL STATUS
# ═══════════════════════════════════════════════════
ufw status verbose
# Note: UFW does NOT affect tailscale0 interface traffic!
# Services on 0.0.0.0 bypass UFW if accessed via Tailscale IP.

# ═══════════════════════════════════════════════════
# 3. SSH CONFIG
# ═══════════════════════════════════════════════════
grep -v "^#\|^$" /etc/ssh/sshd_config | grep -E "Port|Permit|Password|Pubkey|UsePAM|Challenge|Kbd"
# 🔴 CRITICAL flags:
#   PermitRootLogin yes + PasswordAuthentication yes = root brute-forceable
#   PermitRootLogin yes + PasswordAuthentication no  = root with key only (OK)
#   PermitRootLogin prohibit-password = root via sudo/su only (Best)

# ═══════════════════════════════════════════════════
# 4. FAIL2BAN STATUS
# ═══════════════════════════════════════════════════
fail2ban-client status sshd
# Check: Currently banned, Total failed, Banned IP list
# If "Currently failed: 0" but Total failed: 0 = fail2ban may not be working
# Check with: fail2ban-client status

# ═══════════════════════════════════════════════════
# 5. USERS WITH SHELL ACCESS
# ═══════════════════════════════════════════════════
cat /etc/passwd | grep -E "bash|sh$" | cut -d: -f1
# Verify every user is known and should have shell access.
# Unknown users like "admin", "test", "user" are suspicious.

# ═══════════════════════════════════════════════════
# 6. DOCKER EXPOSURE AUDIT
# ═══════════════════════════════════════════════════
docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Ports}}"
# Every entry with 0.0.0.0:PORT is externally exposed.
# Check if each needs to be public or should be 127.0.0.1.

# ═══════════════════════════════════════════════════
# 7. FAILED LOGIN AUDIT
# ═══════════════════════════════════════════════════
lastb | head -15                    # recent failed logins
zgrep "Failed password" /var/log/auth.log* | awk '{print $11}' | sort | uniq -c | sort -rn | head -10
zgrep "Accepted" /var/log/auth.log* | grep -v "localhost\|127.0.0.1\|::1" | awk '{print $11}' | sort | uniq -c | sort -rn | head -10
# Check for brute-force patterns: same IP hitting many usernames
zgrep "Invalid user" /var/log/auth.log* | awk '{print $NF}' | sort | uniq -c | sort -rn | head -10

# ═══════════════════════════════════════════════════
# 8. SOFTWARE VERSIONS (known CVEs)
# ═══════════════════════════════════════════════════
echo "Kernel: $(uname -r)"
echo "SSH: $(ssh -V 2>&1)"
echo "Caddy: $(caddy version 2>&1)"
echo "Docker: $(docker --version 2>&1)"
echo "Nginx: $(nginx -v 2>&1 2>&1)"
echo "Python: $(python3 --version 2>&1)"
echo "Node: $(node --version 2>&1)"
echo "PHP: $(php --version 2>&1 | head -1)"

# ═══════════════════════════════════════════════════
# 9. SMTP RELAY TEST (if Postfix installed)
# ═══════════════════════════════════════════════════
{
  echo "EHLO test"
  echo "MAIL FROM:<test@test.com>"
  echo "RCPT TO:<test@example.com>"
  echo "DATA"
  echo "Subject: Test"
  echo "This is a test."
  echo "."
  echo "QUIT"
} | timeout 5 nc 127.0.0.1 25 2>&1
# If "250 2.0.0 Ok: queued" → authenticated relay works (OK for localhost)
# Check config: postconf -n | grep "mynetworks"
# If mynetworks includes your Docker bridge range, containers can relay.
```

## Multi-Server Security Audit

When auditing multiple servers from one control point:

```bash
# 1. Discover servers via Tailscale
tailscale status

# 2. Check SSH config for all known hosts
cat ~/.ssh/config | grep -A4 "Host "

# 3. Quick connectivity check across all servers
for entry in "225=185.55.243.225:2222" "110=185.55.240.110:2222" "vps3=15.204.211.233:22"; do
  label="${entry%%=*}"
  ip="${entry#*=}"
  host="${ip%:*}"
  port="${ip#*:}"
  
  ping -c 1 -W 2 "$host" >/dev/null 2>&1 && echo "✅ $label ping OK" || echo "❌ $label ping FAIL"
  timeout 3 bash -c "echo >/dev/tcp/$host/$port" 2>/dev/null && echo "  └─ SSH port $port OPEN" || echo "  └─ SSH port $port CLOSED"
done

# 4. Web service check (for servers where SSH is down)
curl -sI --connect-timeout 5 http://<IP>/ 2>&1 | head -5
for port in 80 443 3000 8080 8443 9090 8008 8088; do
  timeout 2 bash -c "echo >/dev/tcp/<IP>/$port" 2>/dev/null && echo "  $port: OPEN" || true
done

# 5. Provider identification (for support/reboot requests)
whois <SERVER_IP> | grep -i "org-name\|descr\|netname\|country"
# → Use this info to find the provider's control panel for SSH recovery

# 6. PTR record check (reverse DNS)
dig -x <SERVER_IP> +short
```

## Security Findings Severity Guide

| Severity | Finding | Action |
|----------|---------|--------|
| 🔴 CRITICAL | IPFS API(5001), Docker API(2375), Redis(6379) on 0.0.0.0 | Change to 127.0.0.1 immediately |
| 🔴 CRITICAL | PermitRootLogin yes + PasswordAuthentication yes | Disable password auth, key-only |
| 🟡 HIGH | Authentik(19000), FlareSolverr(8191) on 0.0.0.0 | Add UFW restrict or Cloudflare tunnel |
| 🟡 HIGH | SMTP open relay (mynetworks too permissive) | Restrict mynetworks |
| 🟢 MEDIUM | Old kernel version | Schedule update |
| 🟢 MEDIUM | fail2ban sshd jail has 0 total failures | Verify fail2ban is monitoring correctly |
| ⚪ INFO | Exposed web ports (80/443, Caddy/Nginx) | Acceptable if behind Cloudflare |

## Intrusion Detection Scan

After the infrastructure scan, run this deeper check for signs of compromise. Covers what mythos-agent does NOT check (OS-level artifacts).

```bash
# ═══════════════════════════════════════════════════
# 1. SUCCESSFUL SSH LOGINS
# ═══════════════════════════════════════════════════
last -20                          # recent logins
grep "Accepted" /var/log/auth.log | tail -20  # SSH accept log
# Verify every IP is known/trusted. Unknown IP = potential breach.

# ═══════════════════════════════════════════════════
# 2. FAILED LOGIN ANALYSIS
# ═══════════════════════════════════════════════════
lastb | head -30                  # failed login attempts
grep "Failed password" /var/log/auth.log | awk '{print $(NF-3)}' | sort | uniq -c | sort -rn | head -10
grep -c "Failed password" /var/log/auth.log  # total failed count

# ═══════════════════════════════════════════════════
# 3. UNAUTHORIZED USER ACCOUNTS
# ═══════════════════════════════════════════════════
cat /etc/passwd | grep -E "bash|sh$" | cut -d: -f1,3,6,7
awk -F: '($3 == "0") {print}' /etc/passwd  # UID 0 accounts (root equivalence)
cat /etc/shadow | grep -v "^.*:!\|^.*:\*"  # users with passwords set (not locked)
# Verify every account is expected.

# ═══════════════════════════════════════════════════
# 4. SSH AUTHORIZED KEYS
# ═══════════════════════════════════════════════════
cat /root/.ssh/authorized_keys
# For each user with shell: cat ~user/.ssh/authorized_keys
# Look for unexpected keys, comment metadata (e.g., "generated-by-openssh" vs "user@laptop")

# ═══════════════════════════════════════════════════
# 5. SUDOERS AUDIT
# ═══════════════════════════════════════════════════
cat /etc/sudoers | grep -v "^#" | grep -v "^$"
ls -la /etc/sudoers.d/
cat /etc/sudoers.d/*
# NOPASSWD entries, unexpected user grants

# ═══════════════════════════════════════════════════
# 6. SYSTEMD SERVICES (unexpected)
# ═══════════════════════════════════════════════════
systemctl list-units --type=service --state=running | grep -v "@" | grep -v "systemd" | grep -v "sshd" | ...
# Look for: cryptominers, reverse shells, unknown web servers

# ═══════════════════════════════════════════════════
# 7. SUSPICIOUS PROCESSES
# ═══════════════════════════════════════════════════
ps aux | grep -v "^root" | grep -v "^systemd+" | grep -v "^message+" | head -20
# Processes running as www-data/nobody/postgres that shouldn't be
ss -tpn | grep ESTAB | grep -v "127.0.0.1" | grep -v "100."  # external connections

# ═══════════════════════════════════════════════════
# 8. RECENTLY MODIFIED SYSTEM BINARIES
# ═══════════════════════════════════════════════════
find /bin /sbin /usr/bin /usr/sbin -mmin -1440 -type f 2>/dev/null | head -10
# Modified system binaries in last 24h = red flag

# ═══════════════════════════════════════════════════
# 9. CRONTAB AUDIT (all users)
# ═══════════════════════════════════════════════════
for user in $(cut -d: -f1 /etc/passwd); do
  crontab -u $user -l 2>/dev/null | grep -v "^#"
done
ls -la /etc/cron.hourly/ /etc/cron.daily/ /etc/cron.weekly/

# ═══════════════════════════════════════════════════
# 10. TEMP DIRECTORIES
# ═══════════════════════════════════════════════════
ls -la /tmp/ | head -20
ls -la /dev/shm/ | head -20
# Hidden files, suspicious scripts, unexpected binaries

# ═══════════════════════════════════════════════════
# 11. KERNEL MODULES
# ═══════════════════════════════════════════════════
lsmod
# Look for: rootkit modules, keyloggers

# ═══════════════════════════════════════════════════
# 12. DNS CONFIG CHECK
# ═══════════════════════════════════════════════════
cat /etc/resolv.conf
# DNS hijacking: unexpected nameservers (especially 8.8.8.8 when not expected)
```

### Clean Intrusion Report Template

```markdown
## Intrusion Detection Results

| Check | Status | Detail |
|-------|--------|--------|
| SSH successful logins | ✅/❌ | IPs: ... |
| Failed login attempts | ⚪ | N total, top IPs: ... |
| Unknown user accounts | ✅/❌ | ... |
| Authorized keys | ✅/❌ | ... |
| System binaries | ✅/❌ | ... |
| Crontabs | ✅/❌ | All expected |
| Suspicious processes | ✅/❌ | ... |
| External connections | ✅/❌ | ... |
| Kernel modules | ✅/❌ | ... |
| DNS | ✅/❌ | ... |

**Verdict:** Clean / Suspicious / Compromised
**Critical findings:** ...
```

## SSH Recovery (When Public IP SSH is Down)

When SSH is down on the public IP but the server is alive (ping/web respond):

### Technique 1: Tailscale Backdoor
If the server has Tailscale, use the Tailscale IP to bypass public firewall:

```bash
# 1. Find the target on Tailscale
tailscale status

# 2. SSH via Tailscale IP (bypasses UFW public IP rules)
ssh -p 2222 root@100.x.x.x "systemctl status sshd"

# 3. Fix the public IP firewall
ssh -p 2222 root@100.x.x.x "ufw allow 22/tcp && ufw allow 2222/tcp"

# 4. Verify public SSH restored
ssh -p 2222 root@<PUBLIC_IP> "hostname"
```

**Prerequisite:** Both servers on the same Tailscale network, SSH key deployed for Tailscale IP authentication.

### Technique 2: Whois → Provider Panel
When no Tailscale access:

```bash
# Identify provider
whois <IP> | grep -i "org-name\|descr\|netname\|country"
# → Layer7 Networks (FR), OVH (FR), Hetzner (DE), Contabo (DE)
# → Search for their control panel: 'https://panel.<provider>.net/'
```

### Common UFW Causes of SSH Failure

| Cause | UFW Symptom | Fix |
|-------|-------------|-----|
| SSH port not in UFW allow list | Port 22/2222 closed but sshd listening | `ufw allow 22/tcp` |
| Own IP blocked as "attacker" | `Anywhere DENY IN <MY_IP>` rule exists | `ufw delete deny from <MY_IP>` |
| Exit node IP blocked | `Anywhere DENY IN 113.x.x.x` (Tailscale exit node) | Same fix |
| fail2ban banned source IP | `f2b-sshd` iptables chain has REJECT rule | `fail2ban-client set sshd unbanip <IP>` |

**Critical insight:** `Anywhere on tailscale0 ALLOW IN` is often present in UFW, creating a backdoor path via Tailscale IP even when the public IP is firewalled. Use this as the recovery path.

## Post-Scan Actions

After each scan, save results to Obsidian for tracking:

```bash
cat > ~/obsidian-vault/Security-Audits/$(date +%F)-audit.md << 'EOF'
---
tags: [security-audit]
server: <hostname>
ip: <IP>
---

## Open Ports
...

## SSH Config
...

## Findings
| Severity | Service | Issue | Fix |
|----------|---------|-------|-----|
| CRITICAL | ... | ... | ... |

## Action Items
- [ ] ...
EOF
```
