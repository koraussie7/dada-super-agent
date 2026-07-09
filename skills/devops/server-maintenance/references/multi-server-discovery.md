# Multi-Server Discovery

## Problem

A user says "110 서버" or "225 서버" — but those are server *nicknames*, not IPs. You need to resolve what they mean and establish connectivity.

## Methodology

### 1. Know Thyself — Identify the Current Server

```bash
# Current server's IPs
hostname -I

# Subnet info
ip route

# Hostname
hostname
```

The last octet of the primary IP is often the user's shorthand. E.g., `185.55.243.225` → "225 서버".

### 2. Search for the Target Server

```bash
# Check /etc/hosts
grep -i "<number>" /etc/hosts

# Check DNS
nslookup <number>.your-domain.com
host <full_ip>

# Check SSH known hosts
grep "<number>" ~/.ssh/known_hosts

# Check SSH config
grep -A5 "Host.*<number>" ~/.ssh/config 2>/dev/null
```

### 3. Try Subnet Guesses

If the user said "110" and the current server is 185.55.243.225, try:
- 185.55.240.110 (same /16, different /24)
- 185.55.243.110 (same /24)
- 10.x.x.110 (internal)
- 192.168.x.110 (internal)

### 4. Connectivity Test

```bash
# Ping (doesn't prove SSH works, but quick sanity)
ping -c 2 -W 2 <IP>

# SSH direct (best check — works even if ping blocked)
ssh -o StrictHostKeyChecking=no -o ConnectTimeout=5 root@<IP> "hostname; echo CONNECTED"
```

### 5. Once Connected, Profile the Server

```bash
ssh root@<IP> "
echo '=== HOST ==='
hostname
hostname -I
echo '=== DISK ==='
df -h /
echo '=== RAM ==='
free -h
echo '=== LOAD ==='
uptime
echo '=== SERVICES ==='
docker ps --format 'table {{.Names}}\t{{.Status}}'
systemctl status nginx --no-pager 2>/dev/null | head -3
systemctl status caddy --no-pager 2>/dev/null | head -3
echo '=== PORTS ==='
ss -tlnp | grep -E ':80|:443|:8000|:8080'
"
```

## Common Patterns in This Infrastructure

| Nickname | IP | Role |
|----------|-----|------|
| 110 | 185.55.240.110 | Loops/TikTok/Pixelfed 서버 — nginx, Docker, loops-app, file storage |
| 225 | 185.55.243.225 | DADA-AI 서버 — FastAPI, Caddy, OpenClaw, OpenCode |

## Pitfalls

- **Ping is NOT a reliable connectivity test** — The 110 server (185.55.240.110) failed ping from 225 but SSH worked fine (different subnet, ICMP possibly blocked). Always try SSH after a failed ping.
- **"110" resolves to 0.0.0.110** without DNS, not 185.55.240.110. Always use the full IP.
- **SSH key setup needs three steps**: (1) generate key on pulling server, (2) append pubkey to ~/.ssh/authorized_keys on target, (3) verify with `-o StrictHostKeyChecking=no` for the first connection.
- **Different subnets** — 110 is on 185.55.240.0/24, 225 is on 185.55.243.0/24. They're different /24s within the same /16. Route between them exists because they share the same gateway upstream.
- **SSH first connection prompts for host key verification** — Always include `-o StrictHostKeyChecking=no` for non-interactive scripted connections. For long-term use, manually accept the host key once or use `-o UserKnownHostsFile=/dev/null`.
