# VPS3 Server & Multi-Server Worker Farm

## Server Inventory

| Server | IP | Specs | Key Services | SSH |
|--------|-----|-------|-------------|-----|
| **225 (privseai)** | 185.55.243.225 | 4-core, 15GB RAM, 232GB disk | DADA API (:8000), Caddy, Flutter web, AnyDesk, Ollama | root (key from ~/.ssh/) |
| **110 (loops-server)** | 185.55.240.110 | 4-core, 7.8GB RAM, 117GB disk | Loops/3PL Docker stack, Flutter SDK, video storage | root / Zu4rtnfsv |
| **VPS3 (vps-6fc99282)** | 15.204.211.233 | 2-core, 1.9GB RAM, 38GB disk | Lightweight tasks, monitoring | ubuntu / YlTywz70QfB88CS |

## Multi-Server Worker Farm Pattern

Use **Hermes cron jobs** as distributed workers that SSH into remote servers. This is lighter than systemd daemons and integrates with Hermes' agent loop for reporting.

### Architecture

```
┌── 225 서버 (Hermes Host) ──────────────────────┐
│                                                  │
│  Cron Scheduler    ───→ Worker 5 (Flutter build) │
│  (local cronjob)   ───→ Worker 6 (Loops check)  │
│                    ───→ Worker 7 (VPS3 monitor) │
│                         ───→ CI/CD               │
│                           │                      │
│                           ▼ SSH                  │
│              ┌────────────┴────────────┐         │
│              ▼                         ▼         │
│     🔵 110 서버 (builds)     🟣 VPS3 (monitor)   │
└──────────────────────────────────────────────────┘
```

### Setup Steps

1. **Passwordless SSH from 225 to each server:**
   ```bash
   ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519 -N ""
   ssh-copy-id root@185.55.240.110
   ssh-copy-id ubuntu@15.204.211.233
   ```

2. **Create helper scripts** in `~/.hermes/scripts/`:
   - `run-on-110.sh` — executes commands on 110 server via SSH
   - `run-on-vps3.sh` — executes commands on VPS3 via SSH
   - `worker-stats.py` — reports load/memory/disk of all 3 servers

3. **Create worker cron jobs** with Hermes' `cronjob` tool:
   - Worker jobs use `deliver='origin'` so results come back to the chat
   - Each worker's prompt tells it to SSH into the target server
   - Example: Worker 5 rsyncs source to 110, builds Flutter there, rsyncs built artifacts back

### Active Workers

| # | Name | Server | Schedule | Function |
|---|------|--------|----------|----------|
| 5 | `dada-worker-5-flutter-build` | 110 | every 30m | rsync source → Flutter build → rsync build/web/ back → Caddy reload |
| 6 | `dada-worker-6-loops-backend` | 110 | every 60m | Docker ps/logs, MySQL ping, disk check |
| 7 | `dada-worker-7-vps3-monitor` | VPS3 | every 30m | free -h, df -h, uptime, top processes |
| — | `dada-cicd-auto-build` | 225 | every 60m | Git change detection → Flutter build → deploy |

### Helper Scripts

**`~/.hermes/scripts/run-on-110.sh`:**
```bash
#!/bin/bash
ssh -o BatchMode=yes -o ConnectTimeout=10 root@185.55.240.110 "cd /root && $*"
```

**`~/.hermes/scripts/worker-stats.py`:** Python script that runs `free -h` / `nproc` / `uptime` / `df -h` on all 3 servers via local execution (225) and SSH (110, VPS3), then prints a formatted summary.

### Pitfalls

- ⚠️ **Flutter SDK must be installed on the build server** (110): rsync the full `/opt/flutter/` directory from 225, then `git config --global --add safe.directory /opt/flutter` to avoid git ownership errors
- ⚠️ **rsync source before each build**: Flutter source changes on 225; always rsync to 110 before running flutter build
- ⚠️ **Flutter build as root**: harmless but noisy warning; worker prompt can ignore it
- ⚠️ **Worker 5 builds on 110, deploys to 225**: After `flutter build web --release` on 110, rsync the `build/web/` directory back to 225's `/var/www/privseai/build/web/`, write a `version.txt`, and reload Caddy
- ⚠️ **CRON environment has no SSH agent**: use `-o BatchMode=yes` explicitly in SSH commands inside cron workers
- ⚠️ **max_concurrent_children**: Increase from default 3 to 10+ when running multi-worker farm. Set in `~/.hermes/config.yaml` under `delegation.max_concurrent_children`
