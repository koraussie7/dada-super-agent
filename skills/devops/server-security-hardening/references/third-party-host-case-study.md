# Third-Party Host Discovery & Containment — Case Study

## Scenario

During a routine security audit of `privseai` (185.55.243.225), an unknown host was discovered on the same /24 subnet: **185.55.243.220**.

## Discovery

### Step 1: Network Scan

```bash
# Scanned neighboring IPs on port 2222 (our SSH port)
for ip in 185.55.243.{220..230}; do
  timeout 1 bash -c "echo >/dev/tcp/$ip/2222" 2>/dev/null && echo "✅ $ip:2222 OPEN"
  timeout 1 bash -c "echo >/dev/tcp/$ip/22" 2>/dev/null && echo "  └─ $ip:22도 열림"
done

# Result: 185.55.243.220 had BOTH port 22 AND 2222 open
```

### Step 2: Service Fingerprinting (via jump host)

Since the local server already had outbound UFW rules that might interfere, we used an existing trusted server (`p2p` / 185.55.240.110) as a jump box:

```bash
ssh -p 2222 root@185.55.240.110 "nmap -sV -T5 -p 21,22,25,53,80,110,143,443,465,587,993,2222 185.55.243.220"
```

### Step 3: Identify the Host

The nmap scan revealed:

| Port | Service | Version |
|:----:|:--------|:--------|
| 21 | FTP | ProFTPD |
| 22 | SSH | OpenSSH 8.7 |
| 25 | SMTP | Postfix |
| 53 | DNS | Bind 9.16.23-RH |
| 80/443 | HTTP | Apache + PHP 7.4.33 |
| 110/143 | POP3/IMAP | Dovecot |
| 465/587 | SMTPS | Postfix |
| 993 | IMAPS | Dovecot |
| 2222 | SFTP | mod_sftp (custom) |

**Hostname:** `biels03.bielsconsultancy.co.uk` — clearly a third-party **web & email hosting server**, not belonging to us.

### Step 4: Bidirectional Blocking

```bash
# Block all traffic FROM that host (inbound)
ufw deny from 185.55.243.220

# Block all traffic TO that host (outbound)
ufw deny out to 185.55.243.220

# Also block specific SSH ports outbound
ufw deny out to 185.55.243.220 port 22
ufw deny out to 185.55.243.220 port 2222
```

### Step 5: Verification

```bash
# Confirm block works
timeout 3 bash -c "echo >/dev/tcp/185.55.243.220/22" 2>&1 && echo "❌" || echo "✅ Blocked"
timeout 3 bash -c "echo >/dev/tcp/185.55.243.220/2222" 2>&1 && echo "❌" || echo "✅ Blocked"
```

### Step 6: Service Connection Audit

After blocking, checked ALL local services for any evidence of past or present connection to the blocked IP:

- **Caddy web logs** → no hits
- **Docker containers** (RustFS, Synapse, LiveKit) → no hits
- **Syncthing** → no hits
- **rclone** → no hits
- **AnyDesk** → no hits
- **Postfix mail logs** → no hits
- **SSH auth logs** (all rotated archives) → no hits
- **Active connections** (ss -tpn) → no hits
- **systemd/cron/config files** → no references

Result: **Zero connections between our services and the third-party host.**

## Key Takeaways

1. **Always fingerprint before blocking** — knowing what the host is (mail server vs SSH server vs database) helps assess risk
2. **Use a jump host for nmap** if the local server has restrictive outbound rules
3. **Block BOTH directions** — inbound prevents them from reaching you, outbound prevents your services from leaking data to them
4. **Audit every service** — P2P services (Syncthing), mesh VPNs (Tailscale), and file sync tools (rclone, AnyDesk) may have auto-connected
5. **Use `zgrep` on ALL rotated logs** — auth.log rotates weekly; early evidence may only exist in older archives
6. **Prefer full IP matching** — grep for `185.55.243.220` not `243.220` to avoid false positives from timestamps and unrelated IPs
