# Server Security Hardening

Remediation procedures for findings discovered during infrastructure scan + intrusion detection. Run AFTER `quick-infrastructure-scan.md` to lock down the server.

## 1. SSH Hardening

```bash
# Disable password auth — key-only
sed -i 's/^PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config
# Also set the PAM equivalent if present
sed -i 's/^ChallengeResponseAuthentication yes/ChallengeResponseAuthentication no/' /etc/ssh/sshd_config

# Restrict root login
sed -i 's/^PermitRootLogin yes/PermitRootLogin prohibit-password/' /etc/ssh/sshd_config

# Clean up duplicate lines (config may have accumulated them across edits)
# Strategy: keep only the LAST occurrence of each directive
for key in PasswordAuthentication PermitRootLogin ChallengeResponseAuthentication; do
  count=$(grep -c "^$key" /etc/ssh/sshd_config)
  if [ "$count" -gt 1 ]; then
    # Delete all but the last occurrence
    tac /etc/ssh/sshd_config | awk -v k="$key" '!seen[k] && $0 ~ "^"k {seen[k]=1} {print}' | tac > /etc/ssh/sshd_config.tmp
    mv /etc/ssh/sshd_config.tmp /etc/ssh/sshd_config
  fi
done

# Apply
systemctl restart sshd
```

### Verification
```bash
grep -E "PasswordAuthentication|PermitRootLogin|ChallengeResponse" /etc/ssh/sshd_config | grep -v "^#"
# Expected:
#   PasswordAuthentication no
#   PermitRootLogin prohibit-password
```

## 2. UFW Firewall Hardening

### Block Dangerous Exposed Ports

Services that should NEVER be on 0.0.0.0 (public):

| Port | Service | Risk |
|------|---------|------|
| 5001 | IPFS API | Full IPFS node control |
| 8191 | FlareSolverr | Proxy service |
| 8643 | Hermes Agent | Agent gateway |
| 16202 | 1Panel | Server management panel |
| 19000/19001 | Authentik | Identity provider |
| 2375 | Docker API | Full host compromise |

```bash
# Block external access (UFW)
for port in 5001 8191 8643 16202 19000 19001 2375; do
  ufw deny $port/tcp 2>/dev/null || true
done
ufw reload
```

**⚠️ UFW rule ordering:** ALLOW rules take priority over DENY rules in UFW's iptables chain layout. If a port has an earlier ALLOW rule followed by a later DENY rule, the ALLOW wins. To fix:
```bash
# Delete the ALLOW rule for that port
ufw status numbered  # find the rule number
ufw delete allow <PORT>/tcp
```

### Remove Accidentally Blocked IPs
```bash
# List all DENY rules that block individual IPs
ufw status numbered | grep "DENY.*Anywhere"
# If you see your own IP blocked:
ufw delete deny from <YOUR_IP>
# Common mistaken blocks: Tailscale exit node IP, VPN gateway, jump server
```

## 3. Fail2Ban Tuning

```bash
cat > /etc/fail2ban/jail.local << 'EOF'
[DEFAULT]
bantime = 24h
findtime = 10m
maxretry = 5

[sshd]
enabled = true
port = 2222                    # match your SSH port
logpath = %(sshd_log)s
backend = %(sshd_backend)s
maxretry = 3
bantime = 72h
EOF
fail2ban-client reload
```

### Verify
```bash
fail2ban-client status sshd
# Expected: Currently failed: 0, Total banned: N (N > 0 on internet-facing servers)
```

### Unban an IP (if legitimate user gets caught)
```bash
fail2ban-client set sshd unbanip <IP>
```

## 4. Docker Port Exposure

Every container mapped to `0.0.0.0:PORT` is accessible from any network. Audit with:

```bash
docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Ports}}"
```

### Fix: Bind to localhost only
```yaml
# In docker-compose.yml, change:
ports:
  - "3000:3000"       # 0.0.0.0:3000 (public)
  - "127.0.0.1:3000:3000"  # localhost only
```

Or update running container port mapping by modifying docker-compose and recreating.

## 5. IPFS API/Gateway Lockdown

IPFS API exposes full node control without auth. Gateway can proxy arbitrary content.

```bash
# Bind API to localhost only
ipfs config Addresses.API /ip4/127.0.0.1/tcp/5001

# Bind Gateway to localhost (if not serving public)
ipfs config Addresses.Gateway /ip4/127.0.0.1/tcp/8082

# Restart
systemctl restart ipfs
```

## 6. Automatic Security Updates

```bash
cat > /etc/apt/apt.conf.d/20auto-upgrades << 'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Download-Upgradeable-Packages "1";
APT::Periodic::AutocleanInterval "7";
APT::Periodic::Unattended-Upgrade "1";
EOF

# Ensure service is active
systemctl enable --now unattended-upgrades
```

## 7. SSH Key Audit & Rotation

### Check all authorized keys
```bash
for u in $(cat /etc/passwd | grep "/home\|/root" | cut -d: -f1); do
  echo "=== $u ==="
  cat /home/$u/.ssh/authorized_keys 2>/dev/null || cat /root/.ssh/authorized_keys 2>/dev/null
done
```

### Remove expired/stale keys
Remove the key line from `~/.ssh/authorized_keys`.

### Distribute new key across servers
```bash
# From control server:
scp -P <PORT> ~/.ssh/<NEW_KEY> root@<SERVER>:~/.ssh/
ssh -p <PORT> root@<SERVER> "cat ~/.ssh/<NEW_KEY>.pub >> ~/.ssh/authorized_keys"
```

## 8. Multi-Server Parallel Hardening

When applying hardening across N servers simultaneously (use deploy_task for parallel execution):

```bash
# Per-server command template:
ssh root@<SERVER> -p <PORT> -i <KEY> '
  # SSH hardening
  sed -i "s/^PasswordAuthentication yes/PasswordAuthentication no/" /etc/ssh/sshd_config
  sed -i "s/^PermitRootLogin yes/PermitRootLogin prohibit-password/" /etc/ssh/sshd_config
  systemctl restart sshd

  # UFW lockdown
  for port in 5001 8191 8643 16202 19000 19001; do
    ufw deny $port/tcp 2>/dev/null
  done
  ufw reload

  # Fail2Ban
  mkdir -p /etc/fail2ban 2>/dev/null
  cat > /etc/fail2ban/jail.local << "JAIL"
[DEFAULT]
bantime = 24h
maxretry = 5
[sshd]
enabled = true
port = 2222
maxretry = 3
bantime = 72h
JAIL
  fail2ban-client reload 2>/dev/null || true

  # Unattended upgrades
  cat > /etc/apt/apt.conf.d/20auto-upgrades << "UPG"
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Download-Upgradeable-Packages "1";
APT::Periodic::Unattended-Upgrade "1";
UPG
  systemctl enable --now unattended-upgrades 2>/dev/null || true
'
```

## Pitfalls

- ⚠️ **Duplicate PermitRootLogin lines:** After multiple edits, `sshd_config` can accumulate duplicates. The last occurrence wins — always verify with `grep` after changes.
- ⚠️ **UFW ALLOW vs DENY ordering:** ALLOW on port X followed by DENY on port X = ALLOW wins. Delete the ALLOW rule, don't add a DENY.
- ⚠️ **Tailscale exit node IP gets blocked:** If a server's UFW blocks the Tailscale exit node IP (used for outbound NAT), all traffic from the control server using that exit node appears blocked. Recovery: SSH via Tailscale IP (bypasses public UFW), then remove the deny rule.
- ⚠️ **fail2ban can ban you:** When changing SSH config or fail2ban rules on a remote server, keep the existing SSH session open until the new session is verified working.
- ⚠️ **Docker restart loses container port binding:** After `docker-compose down && up`, port mappings from the old config apply. Edit docker-compose.yml BEFORE restarting.
