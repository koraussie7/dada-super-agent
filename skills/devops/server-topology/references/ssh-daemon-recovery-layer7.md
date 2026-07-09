# SSH Daemon Recovery — Layer7 Networks (110 Server)

## Context
- **Server**: 110 (p2p, 185.55.240.110), hosted by Layer7 Networks (Germany/France)
- **Problem**: sshd process died — port 22: Connection refused, port 2222: Connection timed out
- **Still alive**: Ping OK, HTTP(80)/HTTPS(443) responded 404, Matrix Synapse on 8008 responded
- **This session**: June 20, 2026

## Diagnosis

```bash
# Port check
nc -zv -w5 185.55.240.110 22       # → Connection refused (sshd not running)
nc -zv -w5 185.55.240.110 2222     # → Connection timed out (firewall or Tailscale down)
nc -zv -w5 185.55.240.110 80       # → Open (nginx running)
curl -s --connect-timeout 5 https://185.55.240.110/  # → 404 page not found
```

## Hosting Provider Identification

```bash
whois 185.55.240.110 | grep -i "org-name\|descr\|netname\|mnt-by"
# → netname: FR-L7NETWORKS-GMBH-20060713
# → address: Gelnhausen, Germany (Layer7 Networks)
```

## Lifeline: Existing SSH Connections

Two SSH sessions from 110→225 were still ESTABLISHED even though sshd was dead:

```bash
ss -tnp | grep 185.55.240.110
# → 185.55.243.225:2222  ←  185.55.240.110:49796  (sshd, PID 3594001)  — interactive session
# → 185.55.243.225:2222  ←  185.55.240.110:51298  (sshd, PID 312174)  — Hermes terminal backend
```

The Hermes terminal commands still worked through these sessions. This bought time to:
- Copy data between servers via rsync (before session closed)
- Prepare recovery scripts
- Diagnose the environment

## Root Cause Theories

1. **OOM killer**: `dmesg | grep -i oom` — check on host after access restored
2. **Disk full**: `df -h` — check disk pressure
3. **Update failure**: Recent `apt upgrade` left stale sshd config
4. **Process crash**: sshd process segfaulted or was killed

## Recovery Paths (Attempted)

### Direct SSH (Failed)
```bash
ssh -i /root/.ssh/id_225to110 root@185.55.240.110 -p 22
# → Connection refused
ssh -i /root/.ssh/id_225to110 root@100.116.169.93 -p 2222
# → Connection refused (Tailscale)
```

### Reverse Tunnel (Not Available)
No reverse SSH tunnel from 110→225 was in place.

### Provider Rescue Mode (Recommended)
Log into Layer7 Networks customer panel → Enable Rescue Mode → Reboot → SSH into rescue system → mount partitions → chroot → enable/start sshd.

### Hermes Config Change (Attempted)
Changed `terminal.backend: ssh` → `terminal.backend: local` in config.yaml, then restarted gateway with `--replace`. This changes where terminal commands execute — from the SSH sandbox (225) to the local machine (wherever Hermes process runs).

## Lessons
- **Always enable Tailscale SSH** (`tailscale up --ssh`) as a fallback access method
- **Set up sshd auto-restart**: `Restart=always` in systemd ssh.service
- **Keep existing SSH sessions alive** during recovery — they're the only lifeline when sshd is down
- **Layer7 Networks** provides standard VPS features (likely KVM console in panel)
