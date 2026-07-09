# Multi-Server Intrusion Detection Checklist

Quick practical scan across multiple servers to detect signs of compromise. Use when user says "서버 시큐리티 체크" or "침입흔적 탐지".

## Phase 1: Network Discovery & Connectivity

```bash
# 1. Check Tailscale network for all known nodes
tailscale status
# → Shows: <tailscale-ip> <hostname> <user> <os> <online-status>
# Note each node's OS and online status — unexpected Windows/Linux nodes = red flag

# 1b. Tailscale SSH status check (critical for audit trail)
tailscale status --json 2>/dev/null | python3 -c "
import json,sys
data=json.load(sys.stdin)
self=data.get('Self',{})
ssh_enabled=self.get('CapMap',{}).get('ssh',{}).get('enabled',False)
print(f'Tailscale SSH (self): {\"ENABLED\" if ssh_enabled else \"DISABLED\"}')
print(f'  Nodes in tailnet: {len(data.get(\"Peer\",[]))}')
for p in data.get('Peer',[]):
    print(f'  - {p.get(\"DNSName\",\"?\")} [{p.get(\"TailscaleIPs\",[\"?\"])[0]}] '
          f'os={p.get(\"OS\",\"?\")} online={p.get(\"Online\",False)}')
" 2>/dev/null
# ⚠️ Tailscale SSH = ENABLED means ANY trusted device on the tailnet can SSH
#    WITHOUT going through sshd or auth.log! No audit trail in /var/log/auth.log.
# ⚠️ Tailscale SSH = DISABLED means Tailscale is NOT an attack vector (this session's findings)

# 2. Check SSH config for known servers
cat ~/.ssh/config

# 3. Test connectivity to each server
# For each server IP:
ping -c 2 -W 3 <IP>                    # server alive?
for port in 22 2222 80 443; do
  timeout 2 bash -c "echo >/dev/tcp/<IP>/$port" 2>/dev/null && echo "  Port $port: OPEN"
done

# 4. If ping works but SSH times out → SSH daemon is DOWN, not the server
# Web ports (80/443) open + SSH (22/2222) closed = SSH service issue, not network
```

### Tailnet Trust Assessment

After identifying all nodes, evaluate trust:

| Finding | Action |
|---------|--------|
| Unknown device in tailnet | Investigate — could be compromised user's machine or unauthorized join |
| Old device that was never cleaned up | Remove via Tailscale admin console |
| Tailscale SSH globally enabled | Disable or add ACL restrictions |
| Tailnet Lock not enabled | Enable for critical production tailnets |
| No SSH ACL file | `ls /var/lib/tailscale/*acl*` — no file = default allow-all between nodes |

## Phase 2: SSH Audit (Per Accessible Server)

```bash
# SSH config — check for dangerous settings
grep -E "^PermitRootLogin|^PasswordAuthentication|^Port" /etc/ssh/sshd_config

# 🔴 CRITICAL if BOTH are yes:
#   PermitRootLogin yes + PasswordAuthentication yes → brute force target
# Fix: PasswordAuthentication no / PermitRootLogin prohibit-password

# Authorized keys — verify all keys are expected
cat ~/.ssh/authorized_keys
# Spot check: each key should have a recognizable comment (user@hostname)

# Failed login attempts — quantify brute force
echo "Total failed: $(grep -c 'Failed password' /var/log/auth.log)"
echo "Top attacking IPs:"
grep "Failed password" /var/log/auth.log | awk '{print $(NF-3)}' | sort | uniq -c | sort -rn | head -10

# Successful logins — verify only expected IPs
grep "Accepted" /var/log/auth.log | grep -v "localhost\|127.0.0.1" | awk '{print $11}' | sort | uniq -c | sort -rn

# lastb — recently failed login details
lastb | head -30
```

## Phase 3: User & Privilege Audit

```bash
# 1. UID 0 accounts (root-equivalent)
awk -F: '($3 == "0") {print}' /etc/passwd
# Only 'root' should appear. Anything else = backdoor

# 2. Users with shell access
cat /etc/passwd | grep -E "bash|sh$" | cut -d: -f1,3,6
# Verify each account is expected

# 3. Shadow file — check for unexpected accounts with passwords
cat /etc/shadow | grep -v "^.*:!\|^.*:\*" | grep -v "^root:" | grep -v "^systemd" | ...

# 4. Sudoers check
cat /etc/sudoers | grep -v "^#" | grep -v "^$"
ls /etc/sudoers.d/
```

## Phase 4: Process & Service Audit

```bash
# 1. Suspicious processes (non-root, non-standard)
ps aux | grep -v "^root" | grep -v "^<known_users>" | grep -v "^messagebus" | head -20

# 2. External network connections
ss -tpn | grep ESTAB | grep -v "127.0.0.1" | grep -v "::1" | grep -v "100." | grep -v "<trusted_ips>"

# 3. All listening ports (non-localhost)
ss -tlnp | grep -v "127.0.0.1" | grep -v "::1" | grep -v "100." | grep LISTEN

# 4. Systemd services — spot unexpected ones
systemctl list-units --type=service --state=running | grep -v "systemd" | grep -v "sshd" | ...

# 5. Crontab (all users)
for user in $(cut -d: -f1 /etc/passwd); do
  crontab -u $user -l 2>/dev/null | grep -v "^#"
done
```

## Phase 5: Binary & File Integrity

```bash
# Recently modified system binaries (24h)
find /bin /sbin /usr/bin /usr/sbin -mmin -1440 -type f 2>/dev/null | head -20

# SUID files
find /usr -type f -perm -4000 2>/dev/null | head -30

# Hidden files in /root (ignore common config dirs)
ls -la /root/.* | grep -v "\.bash\|\.ssh\|\.config\|\.local\|\.cache" | head -30

# /tmp audit — look for suspicious files/tools
ls -la /tmp/ | head -30

# /dev/shm audit — look for unexpected shared memory (rootkit hiding)
ls -la /dev/shm/ | head -20
```

## Phase 6: Network Infrastructure

```bash
# DNS check — ensure not hijacked
cat /etc/resolv.conf

# PTR check for each server IP
nslookup <IP> 2>/dev/null | tail -5
whois <IP> | grep -i "netname\|org-name\|country" | head -5

# Check known_hosts for unexpected host entries
cat ~/.ssh/known_hosts | awk '{print $1}' | sort -u
```

## Phase 7: Web Service Fingerprinting (Inaccessible Servers)

For servers where SSH is down, check what's running via web ports:

```bash
# Web service identification
curl -sI --connect-timeout 5 http://<IP> 2>&1 | head -10
curl -sI --connect-timeout 5 https://<IP> -k 2>&1 | head -5

# Port scan common service ports
for port in 22 80 443 3000 4000 8080 8008 8443 9090; do
  timeout 2 bash -c "echo >/dev/tcp/<IP>/$port" 2>/dev/null && echo "  $port: OPEN"
done

# Identify specific services
# 8008: Synapse/1.152.1 = Matrix server
# 8088: Pixelfed = image sharing platform
# 301 redirect on 80 → likely nginx reverse proxy
# 502 on HTTPS → backend down but nginx running
```

## Phase 8: Findings Aggregation

After checking all servers, produce a summary table:

| Server | Status | Users | SSH Config | Brute Force | Suspicious |
|--------|--------|-------|------------|-------------|------------|
| 225 (privseai) | ✅ Local access | root + N service accounts | ⚠️ PasswordAuth yes | 31 failed (7 IPs) | None |
| 110 | ❌ SSH down | — | — | — | Web: Synapse, Pixelfed up |
| VPS3 | ❌ Unreachable | — | — | — | Web: 404 (nginx 1.24) |

## 🚩 Red Flags (Immediate Action)

| Flag | What to Check | Priority |
|------|---------------|----------|
| UID 0 account besides root | `/etc/passwd` | 🔴 Immediate |
| Unknown SSH key in authorized_keys | `~/.ssh/authorized_keys` | 🔴 Immediate |
| Recently modified system binaries | `find /bin /sbin /usr/bin` | 🔴 Immediate |
| Unexpected systemd service | `systemctl list-units` | 🟡 Review |
| SUID on unusual binary | `find /usr -perm -4000` | 🟡 Review |
| Fail2ban not running | `fail2ban-client status` | 🟡 Fix |
| PasswordAuthentication yes | `/etc/ssh/sshd_config` | 🟡 Fix |
| PermitRootLogin yes | `/etc/ssh/sshd_config` | 🟡 Fix |

## Pitfalls

- **Empty auth.log doesn't mean no attempts** — logs rotate weekly. Run `zgrep` on ALL `auth.log*` files (including `.gz`)
- **"Connection timed out" ≠ "Connection refused"** — timeout means network blocking/firewall (server may be up), refused means nothing listening on that port
- **Exit node breaks multi-server ops** — Tailscale exit node routes ALL traffic through remote location, including traffic to other OVH servers. Always disable after geo-sensitive operations
- **Web port 80/443 OPEN but SSH CLOSED** = SSH service issue, not server down. Recovery requires provider KVM/console OR Tailscale internal IP access (if on same Tailscale network)
- **Too many authentication failures** from SSH probes can temporarily lock out legitimate keys. Check fail2ban before deciding keys are wrong
- **UFW does NOT affect tailscale0 interface** — If the target server is on your Tailscale network, you can always SSH via its Tailscale IP (100.x.x.x) regardless of UFW rules. **This is the #1 recovery method** when public IP SSH times out
- **UFW DENY after ALLOW for different ports** — If you add `ufw deny 5001` but an earlier `ufw allow 16202/tcp` exists, the ALLOW may still apply to port 16202. UFW rules are processed top-down; the first match wins. To truly block a port, **delete the ALLOW rule**, don't just add a DENY
- **lastlog "Never logged in" despite thousands of SSH sessions** — lastlog can reset on reboot or when wtmp rotates. Cross-check with `last` and `grep Accepted /var/log/auth.log*` before concluding data was tampered with
- **SSH connection flood from a single server** — If one server shows 68,000+ SSH connections from another server in your fleet, investigate the source tool (e.g., opencode-bot, CI/CD agent). It may be normal automated polling but should be verified
- **Parallel scanning with delegate_task** — For multi-server audits, use `delegate_task` with one task per inaccessible server and one per accessible server. Each gets an isolated context; results are returned together. Pass connection details in the task `context` field
