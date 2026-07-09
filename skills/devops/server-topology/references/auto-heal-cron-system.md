# Auto-Heal Cron System — Complete Deployment

Full deployable scripts and setup commands for autonomous server self-healing on both 225 (privseai) and 110 (p2p) servers.

## File Structure

```
/root/scripts/
├── auto-heal-225.sh     → 225 server (every 15 min)
├── auto-heal-110.sh     → 110 server (every 12 min)
├── watchdog.sh          → Both servers (every hour)
├── delegate.sh          → Send task to tmux agent
└── agent-status.sh      → Check all tmux agents
```

## 1. Auto-Heal: 225 (privseai)

**Path:** `/root/scripts/auto-heal-225.sh`

**Schedule:** `*/15 * * * *` (cron)

```bash
#!/bin/bash
LOG="/var/log/auto-heal.log"
log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" >> "$LOG"; }
notify() { log "⛑️ $*"; }

# DISK
DISK_PCT=$(df / | tail -1 | awk '{print $5}' | sed 's/%//')
if [ "$DISK_PCT" -gt 85 ]; then
  log "⚠️ DISK CRITICAL: ${DISK_PCT}%"
  docker system prune -f --volumes 2>/dev/null
  journalctl --vacuum-time=3d 2>/dev/null
  find /root/.cache -type f -atime +30 -delete 2>/dev/null
  find /tmp -type f -atime +7 -delete 2>/dev/null
  log "✅ Auto-clean complete"
fi

# CADDY
if ! systemctl is-active --quiet caddy; then
  notify "🔥 Caddy DOWN!"; systemctl start caddy 2>/dev/null
  systemctl is-active --quiet caddy && log "✅ Caddy restarted" || notify "💀 Caddy restart FAILED"
fi

# DOCKER CONTAINERS
for container in loops-app loops-horizon loops-scheduler loops-redis loops-db; do
  docker ps --format '{{.Names}}' | grep -q "^${container}$" || {
    notify "🔥 $container DOWN!"; docker start "$container" 2>/dev/null && log "✅ $container restarted"
  }
done
for container in authentik-server-1 authentik-worker-1 authentik-redis-1 authentik-postgresql-1; do
  docker ps --format '{{.Names}}' | grep -q "^${container}$" || {
    notify "🔥 $container DOWN!"; docker start "$container" 2>/dev/null && log "✅ $container restarted"
  }
done

# HERMES
if ! pgrep -f "hermes_cli.main gateway" > /dev/null; then
  notify "🔥 Hermes DOWN!"
  nohup /root/.hermes/hermes-agent/venv/bin/python -m hermes_cli.main gateway run --replace > /dev/null 2>&1 &
  sleep 5
  pgrep -f "hermes_cli.main gateway" > /dev/null && log "✅ Hermes restarted" || notify "💀 Hermes restart FAILED"
fi

# SSL CERT
for cert in /etc/letsencrypt/live/*/fullchain.pem; do
  [ -f "$cert" ] || continue
  EXPIRY=$(openssl x509 -enddate -noout -in "$cert" 2>/dev/null | cut -d= -f2)
  EXPIRY_EPOCH=$(date -d "$EXPIRY" +%s 2>/dev/null)
  DAYS_LEFT=$(( (EXPIRY_EPOCH - $(date +%s)) / 86400 ))
  [ "$DAYS_LEFT" -lt 7 ] && notify "⚠️ Cert expiring in ${DAYS_LEFT}d: $cert"
done

# SSH
systemctl is-active --quiet ssh || (notify "🔥 SSH DOWN!"; systemctl restart ssh)

log "✅ Auto-heal cycle complete"
```

## 2. Auto-Heal: 110 (p2p)

**Path:** `/root/scripts/auto-heal-110.sh`

**Schedule:** `*/12 * * * *` (cron)

```bash
#!/bin/bash
LOG="/var/log/auto-heal.log"
log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" >> "$LOG"; }
notify() { log "⛑️ $*"; }

# DISK
DISK_PCT=$(df / | tail -1 | awk '{print $5}' | sed 's/%//')
[ "$DISK_PCT" -gt 85 ] && {
  docker system prune -f --volumes 2>/dev/null
  journalctl --vacuum-time=3d 2>/dev/null
  log "⚠️ Disk ${DISK_PCT}% — cleaned"
}

# NGINX
systemctl is-active --quiet nginx || (notify "🔥 nginx DOWN!"; systemctl restart nginx)

# K3S
systemctl is-active --quiet k3s || (notify "🔥 k3s DOWN!"; systemctl restart k3s)

# SSH
systemctl is-active --quiet ssh || (notify "🔥 SSH DOWN!"; systemctl restart ssh)

# FAIL2BAN
systemctl is-active --quiet fail2ban || (systemctl restart fail2ban; log "✅ fail2ban restarted")

# DOCKER CASUALTIES
for container in $(docker ps -a --format '{{.Names}}' 2>/dev/null); do
  docker ps --format '{{.Names}}' | grep -q "^${container}$" || {
    docker start "$container" 2>/dev/null && log "✅ $container restarted"
  }
done

# UFW — Ensure 225 is allowed (prevents SSH lockout)
UFW_225=$(ufw status verbose 2>/dev/null | grep "185.55.243.225" | head -1)
[ -z "$UFW_225" ] && {
  ufw allow from 185.55.243.225 to any port 22 2>/dev/null
  log "✅ Added 225 to UFW allow list"
}

# MEMORY
MEM_PCT=$(free | grep Mem | awk '{print int($3/$2 * 100)}')
[ "$MEM_PCT" -gt 90 ] && log "⚠️ Memory CRITICAL: ${MEM_PCT}%"

log "✅ Auto-heal 110 complete"
```

## 3. Dual-Server Watchdog

**Path:** `/root/scripts/watchdog.sh` (installed on BOTH servers)

**Schedule:** `0 * * * *` (hourly) on 225, `30 * * * *` on 110

```bash
#!/bin/bash
REPORT=""; WARNINGS=0

check_225() {
  DISK=$(df -h / | tail -1 | awk '{print $5}')
  [ "$(echo $DISK | sed 's/%//')" -gt 85 ] && REPORT+="⚠️ 225 DISK: ${DISK}\n" && WARNINGS=$((WARNINGS+1))
  systemctl is-active --quiet caddy || { REPORT+="🔥 225 Caddy DOWN\n"; WARNINGS=$((WARNINGS+2)); }
  systemctl is-active --quiet ssh || { REPORT+="🔥 225 SSH DOWN\n"; WARNINGS=$((WARNINGS+3)); }
  pgrep -f "hermes_cli.main gateway" >/dev/null || { REPORT+="🔥 225 Hermes DOWN\n"; WARNINGS=$((WARNINGS+3)); }
}

check_110() {
  local out=$(ssh -o StrictHostKeyChecking=no -i /root/.ssh/id_225to110 root@185.55.240.110 -p 22 '
    DISK=$(df -h / | tail -1 | awk "{print \$5}")
    [ "$(echo $DISK | sed "s/%//")" -gt 85 ] && echo "DISK:$DISK"
    systemctl is-active --quiet nginx || echo "NGINX:DOWN"
    systemctl is-active --quiet ssh || echo "SSH:DOWN"
    systemctl is-active --quiet k3s || echo "K3S:DOWN"
  ' 2>/dev/null)
  while IFS= read -r line; do
    case "$line" in DISK:*) REPORT+="⚠️ 110 DISK: ${line#DISK:}\n"; WARNINGS=$((WARNINGS+1));; NGINX:*) REPORT+="🔥 110 nginx DOWN\n"; WARNINGS=$((WARNINGS+2));; SSH:*) REPORT+="🔥 110 SSH DOWN\n"; WARNINGS=$((WARNINGS+3));; K3S:*) REPORT+="🔥 110 k3s DOWN\n"; WARNINGS=$((WARNINGS+2));; esac
  done <<< "$out"
}

check_225; check_110
if [ "$WARNINGS" -gt 0 ]; then
  echo -e "⚠️ Watchdog Report\n${REPORT}Total: ${WARNINGS} issues"
  echo "[$(date)] $WARNINGS issues" >> /var/log/watchdog.log
else
  echo "✅ Both servers healthy"
  echo "[$(date)] ✅ All clear" >> /var/log/watchdog.log
fi
```

## 4. Agent Delegation Tools

**Delegate script** (`/root/delegate.sh`):
```bash
#!/bin/bash
AGENT=$1; shift; TASK="$*"
[ -z "$AGENT" ] && { echo "Usage: delegate.sh <1-4> \"task\""; exit 1; }
tmux send-keys -t agent-$AGENT "clear; echo '=== NEW TASK ==='; echo '$TASK'" Enter
echo "✅ Sent to Agent-$AGENT"
```

**Status script** (`/root/agent-status.sh`):
```bash
#!/bin/bash
for i in 1 2 3 4; do
  if tmux has-session -t agent-$i 2>/dev/null; then
    echo "🤖 Agent-$i: $(tmux capture-pane -t agent-$i -p | tail -3 | tr '\n' ' ')"
  else
    echo "💀 Agent-$i: OFFLINE"
  fi
done
```

## 5. Cron Installation Commands

```bash
# 225
chmod +x /root/scripts/auto-heal-225.sh /root/scripts/watchdog.sh
(crontab -l 2>/dev/null; echo "*/15 * * * * /root/scripts/auto-heal-225.sh >/dev/null 2>&1") | crontab -
(crontab -l 2>/dev/null; echo "0 * * * * /root/scripts/watchdog.sh | grep -v 'All clear' || true") | crontab -

# 110
scp -i /root/.ssh/id_225to110 /tmp/auto-heal-110.sh root@110:/root/scripts/
scp -i /root/.ssh/id_225to110 /root/scripts/watchdog.sh root@110:/root/scripts/
ssh root@110 'chmod +x /root/scripts/*.sh
(crontab -l 2>/dev/null; echo "*/12 * * * * /root/scripts/auto-heal-110.sh >/dev/null 2>&1") | crontab -
(crontab -l 2>/dev/null; echo "30 * * * * /root/scripts/watchdog.sh | grep -v "All clear" || true") | crontab -'
```

## 6. Agent Session Initialization

```bash
# On each server
for i in 1 2 3 4; do
  tmux kill-session -t agent-$i 2>/dev/null
  tmux new-session -d -s agent-$i
  tmux send-keys -t agent-$i "echo '🤖 Agent-$i READY | $(hostname)'" Enter
done
```

## 7. Verify Everything Running

```bash
crontab -l | grep -E "auto-heal|watchdog"
pgrep -af "hermes_cli.main"
tmux list-sessions | grep agent
tail -3 /var/log/auto-heal.log
```

## 8. Troubleshooting

| Symptom | Likely Cause | Fix |
|---------|------------|-----|
| No auto-heal log | Script not cron'd or permission denied | `crontab -l`, `chmod +x` |
| tmux sessions gone after reboot | No persistence | Add to rc.local or systemd oneshot |
| Auto-heal log grows large | No log rotation | Add `logrotate` config for `/var/log/auto-heal.log` |
| Watchdog SSH fails | SSH key missing or peer sshd down | Check `ssh -i <key> root@<peer> hostname` |
| Container keeps crashing | Underlying image issue or resource limits | Check `docker logs <container> --tail 20` |

## 9. Log Size Management

Add `/etc/logrotate.d/auto-heal`:
```
/var/log/auto-heal.log {
  daily
  rotate 7
  compress
  missingok
  notifempty
}
```
