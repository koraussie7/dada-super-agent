---
name: server-maintenance
description: "Linux server maintenance — disk cleanup, cache directory reference, multi-server discovery, Korean diagnostics, service health, docker/snap/flutter cleanup, temp file management, and space reclamation."
version: 1.4.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [devops, server, maintenance, disk-cleanup, docker, snap, security-hardening, firewall, fail2ban]
    related_skills: [project-health-audit, security-audit, self-hosted-docker-deployment]
---

# Server Maintenance

## Overview

Systematic Linux server maintenance procedures covering disk space reclamation, service health verification, infrastructure security hardening, and cleanup of common space hogs (Docker, Rust, Snap, Flutter, Android SDK, build artifacts, temp files).

## When to Use

- User says "서버공간 부족" / "disk full" / "server space low"
- `df -h` shows >80% disk usage
- Before installing new large packages
- Regular monthly maintenance
- User says "서버 보안 체크" / "security check" / "check server security"

## Pre-Deployment Health Check

When the user wants to install a new service (Docker Compose app, web service, monitoring tool), run this **before** cloning or configuring anything. This ensures the server can handle the new load.

### Quick Fit Check

```bash
# Resource availability
echo "=== DISK ===" && df -h / && echo "=== RAM FREE ===" && free -h | awk '/Mem:/ {print $3 " used / " $2 " total (" $4 " available)"}'
echo "=== SWAP ===" && free -h | grep Swap
echo "=== DOCKER USAGE ===" && docker system df 2>/dev/null | head -3
echo "=== RUNNING CONTAINERS (count: $(docker ps -q | wc -l)) === && docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"
echo "=== PORT CHECK ===" && ss -tlnp
```

**⚠️ CRITICAL: Swap check** — If Swap shows 0B and you're deploying a large Docker Compose app (Sentry, GitLab, etc.), configure swap FIRST. Without swap, memory exhaustion causes kernel panics and server reboot loops.

**Triage (based on real server profiles on this infrastructure):**
- **15 GB RAM / 232 GB disk (privseai server):** Can run Sentry full-stack (~6 GB RAM) if >= 4 GB free and >= 20 GB disk free.
- **8 GB RAM / 80 GB disk (small VPS):** Only run minimal/errors-only Sentry profile, or lighter apps (Plausible, Matomo).
- **< 4 GB RAM:** Don't attempt Sentry or GitLab full stack.

### Check Target Port

```bash
PORT=<proposed_port>
ss -tlnp | grep ":$PORT " || echo "Port $PORT is free"
```

### Check Reverse Proxy Compatibility

```bash
systemctl is-active caddy 2>/dev/null || systemctl is-active nginx 2>/dev/null || echo "No reverse proxy active"
grep -r "reverse_proxy\|proxy_pass" /etc/caddy/ /etc/nginx/ 2>/dev/null | head -10
```

### Port Conflict Scenarios (from real deployments)

| New Service | Default Port | Common Conflict | Resolution |
|------------|-------------|-----------------|------------|
| Sentry | 9000 | Rarely used | Usually free |
| GitLab | 80, 443 | Caddy/nginx always on these | Change GitLab ports or use subdomain with Caddy proxy |
| Matomo | 8080 | OpenCode (4096), DADA (8000) | Change to 8081 |
| MinIO Console | 9001 | Sentry (if already on 9000) | Check before installing both |

When conflicts are found, either change the port in `.env` or mark the port in `docker-compose.override.yml`.

### Full Deployment Workflow

For the complete workflow (clone → configure → handle interactive installers → verify → reverse proxy), see the `self-hosted-docker-deployment` skill.

---

## Quick Health Check

When the user says "서버상태 체크" / "check server status" / "server health", **this is the FIRST priority** — run this comprehensive check sequence BEFORE any other conversation topic or task:

For **remote servers** (e.g., "110서버 점검" / "Loops 백엔드 점검"), see `references/remote-docker-stack-healthcheck.md` — it covers SSH-based container checks, restart counts, log inspection, database health, and credential discovery for remote Docker stacks.

### Priority Rule

The user's explicit request to check server status MUST be fulfilled immediately. Do NOT:
- Greet or chat first
- Propose other tasks (builds, deployments, etc.)
- Discuss unrelated topics
- Ask questions about other projects

Run Steps 1-3 below and report the summary first. Only after delivering the status report should you engage with any follow-up the user introduces.

### ⚠️ Pitfall: Sidetracking + User Preference for Direct Execution

**When asked to check server status, it's tempting to start a conversation about other work (builds, config changes, etc.) instead of just doing the check. Don't.**

The user communicates in terse Korean and expects:
- Direct, silent execution of the requested task
- No proposals for other work, no chatting about older context
- No over-explanation or commentary
- If you're wrong, they'll correct you — listen and pivot immediately without defending

**Special pitfall: Stale compacted context.** If a previous session's context mentions a project (e.g., "kbizhub-new analysis"), do NOT assume the user wants to continue that work. Verify by executing the CURRENT request first. The user's most recent command is what matters — not the compacted history.

**Pattern to follow:**
```
User: "지금 서버상태 체크해조"
→ DO: run the health check commands immediately
→ DON'T: mention old projects, propose builds, or discuss unrelated work

User: "그걸 다 지우고 방금 작업한 거를 kbiz 에다 인젝션"
→ DO: confirm what "방금 작업한 거" refers to (search sessions, check their replies)
→ DON'T: rush to delete things without full understanding
```

The server status check is what was asked for. Execute it end-to-end before engaging any other topic the user or you might bring up.

### Step 1: System Resources

```bash
# Disk usage
df -h /

# Memory
free -h

# Uptime & load
uptime
```

### Step 1b: Memory Hog Analysis (when user asks "메모리 가장 많이쓰는게 모야" / "what's using all the RAM")

Run this when the user specifically asks about memory-hungry processes:

```bash
# Process-level: top 15 by RSS
ps aux --sort=-%mem | head -15

# Docker container-level: live memory usage
docker stats --no-stream 2>/dev/null | head -10
```

**Common memory hogs on this server (historical):**
| Process | Typical RSS | Notes |
|---------|------------|-------|
| Marqo (Docker) | 4–5 GB | Vector search engine. If unused, `docker stop marqo && docker rm marqo` frees ~4.5 GB. Also remove `marqo-os` (~1.5 GB). |
| Vespa container (Java) | 1–1.5 GB | Search engine, part of the Hermes stack. |
| OpenSearch (Java) | 1–1.5 GB | Hermes search backend. |
| Hermes API (uvicorn) | 1–2 GB | Python FastAPI, fluctuates with traffic. |
| Pyright LSP | 300–500 MB each | Usually 2 instances. |

**Memory recovery actions (ask user first):**
- `docker stop marqo && docker rm marqo` — removes 4.5 GB Marqo container
- `docker stop marqo-os && docker rm marqo-os` — removes 1.5 GB Marqo-OS container
- `pm2 flush` — clears PM2 log buffers (minor)

### Step 2: Web Server & System Services

```bash
# Caddy (common on this server)
systemctl status caddy 2>/dev/null | head -5

# nginx (if present)
systemctl status nginx 2>/dev/null | head -5

# User-scoped systemd services (may conflict with PM2)
systemctl --user list-units --type=service --state=running 2>/dev/null | head -10

# List all listening ports (what's running?)
ss -tlnp
```

### Step 3: Backend Services

```bash
# Python services on common ports
ps aux | grep python | grep -v grep

# Node services
ps aux | grep node | grep -v grep

# Check specific ports for known services
ss -tlnp | grep -E "8000|8080|3000|5173|8765|8501|8502"
```

### Step 4: Application Health Endpoints

After confirming the web server and backend are running, check specific API endpoints:

```bash
# Generic health check
curl -s -o /dev/null -w "%{http_code}" http://localhost:<PORT>/health

# Application-specific endpoints that should return 200
# (adjust paths based on project setup)
```

### Step 5: Content Serving Verification

If the app serves media (videos, images):

```bash
# Verify a media file actually serves (check HTTP status + size)
curl -s -o /dev/null -w "HTTP %{http_code} Size: %{size_download}" "<MEDIA_URL>"
```

### Step 6: Report Summary

Report key facts in a compact format:

| Area | Status | Detail |
|------|--------|--------|
| Web Server | ✅/❌ | Caddy/nginx status |
| Backend :PORT | ✅/❌ | PID, uptime |
| Disk | 🟢/🟡/🔴 | % used |
| RAM | ✅/❌ | free/available |
| Load | ✅/❌ | load average |
| API Health | ✅/❌ | specific endpoints |

**⚠️ Pitfall:** Always check `/loops/feed` or similar data endpoints separately — a 200 from `/health` doesn't mean the data pipeline is working. The health check may pass while the actual content feed fails (e.g., proxy misconfiguration, file path change). Always verify the content-producing endpoint directly.

## Swap Memory Setup

Configure swap to prevent OOM crashes when running memory-intensive services.

### When to Set Up Swap

- Before deploying large Docker Compose apps (Sentry, GitLab, etc.)
- When `free -h | grep Swap` shows "Swap: 0B" (no swap configured)
- When the server has limited RAM (< 16GB) and runs multiple services

### Procedure

```bash
# 1. Check current swap status
free -h | grep Swap
swapon --show

# 2. Create swap file (adjust size: 8GB for 16GB RAM machines, 32GB for storage-heavy workloads)
sudo fallocate -l 8G /swapfile

# 3. Secure permissions (root-only access)
sudo chmod 600 /swapfile

# 4. Format as swap
sudo mkswap /swapfile

# 5. Enable swap immediately
sudo swapon /swapfile

# 6. Verify
swapon --show
free -h

# 7. Make permanent (survives reboots)
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab

# 8. (Optional) Adjust swappiness — lower = less aggressive swap usage
#    Default 60 is fine for most. Set to 10-30 for SSDs to reduce write wear.
# cat /proc/sys/vm/swappiness
# echo 'vm.swappiness=30' | sudo tee -a /etc/sysctl.d/99-swap.conf
```

### Common Sizing

| RAM | Swap Size | Use Case |
|-----|-----------|----------|
| 8 GB | 4-8 GB | Light server with small Docker stacks |
| 16 GB | 8-16 GB | General purpose, multiple services |
| 16 GB | 32 GB | Heavy workloads, Sentry/Kafka/ClickHouse |
| 32 GB+ | 8 GB | Mostly sufficient, swap is emergency buffer |

### Pitfalls

- **Swap on HDD is slow** — If the system actively uses swap on a mechanical drive, performance tanks. For SSD/NVMe it's fine.
- **Swappiness too high** — Default 60 means the kernel starts swapping at 40% RAM usage. For servers with ample RAM, reduce to 10-30.
- **Cannot resize swapfile** — To change size: `sudo swapoff /swapfile`, delete, recreate at new size, `mkswap`, `swapon`.
- **fallocate vs dd** — `fallocate` is instant (allocates space, doesn't write). On some filesystems (ZFS, ancient ext4), use `dd if=/dev/zero of=/swapfile bs=1M count=<SIZE_IN_MB>` instead.

## SSH Keepalive Configuration

Prevent SSH connections from dropping due to inactivity or NAT timeouts.

### Server-Side (sshd_config)

```bash
# Edit /etc/ssh/sshd_config or add to /etc/ssh/sshd_config.d/keepalive.conf
sudo tee /etc/ssh/sshd_config.d/keepalive.conf << 'EOF'
TCPKeepAlive yes
ClientAliveInterval 30
ClientAliveCountMax 120
EOF

# Apply
sudo systemctl restart sshd

# Verify
sudo sshd -T | grep -E "clientalive|tcpkeepalive"
# Expected:
# clientaliveinterval 30
# clientalivecountmax 120
# tcpkeepalive yes
```

**Effect:** Server sends keepalive every 30 seconds. After 120 missed (60 min), disconnects. This keeps SSH alive through NAT/firewall timeouts.

### Client-Side (~/.ssh/config)

```bash
# For specific hosts
Host my-server
    HostName example.com
    ServerAliveInterval 30
    ServerAliveCountMax 120

# Or globally
echo 'ServerAliveInterval 30' >> ~/.ssh/config
echo 'ServerAliveCountMax 120' >> ~/.ssh/config
```

### Related Skills

For deploying large applications safely, see `self-hosted-docker-deployment`. For troubleshooting SSH connection issues, see `infrastructure-security-hardening` reference.

---

## Diagnostic Sequence (Maintenance)

### Step 1: Assess Overall Usage

```bash
df -h
```

### Step 2: Find Top Space Users

```bash
# Root-level overview
du -sh /* 2>/dev/null | sort -rh | head -15

# /home if it's separate
du -sh /home/* 2>/dev/null | sort -rh | head -10

# /var (logs, caches, docker, snap)
du -sh /var/* 2>/dev/null | sort -rh | head -10

# /tmp
du -sh /tmp/* 2>/dev/null | sort -rh | head -10

# Docker
docker system df 2>/dev/null
```

### Step 2b: When `du` Times Out (Deep Directories)

On servers with hundreds of projects in `/root/`, `du -sh /root/*` can hang for 30+ seconds or time out entirely. Use a two-phase approach:

**Phase 1 — Quick file-size scan:**
```bash
# Sorted by size, lists files AND directories (shows their first-level contents)
ls -lhS /root/ | head -20
```
This returns instantly and reveals:
- Large standalone files (`.tar.xz`, `.deb`, `.jar`, `.tar.gz` — often from old installs)
- Directories whose first-level children total significant size

**Phase 2 — Targeted directory inspection:**
```bash
# Check specific directories individually (won't timeout)
for dir in /root/.hyperspace /root/.cache /root/super-ai-agent /root/liberty-reach /root/loops-fork /root/elk /root/DADA-AI; do
  du -sh "$dir" 2>/dev/null
done

# For the deepest dirs, probe subdirectories directly:
du -sh /root/.hyperspace/* 2>/dev/null | sort -rh | head -5
du -sh /root/.cache/* 2>/dev/null | sort -rh | head -10
```

## Cleanup Procedures

### 1. Docker Cleanup

**Check state first:**
```bash
docker ps -a                     # Any running containers?
docker images                    # What images exist?
docker volume ls                 # What volumes exist?
```

**Safe cleanup (keeps running containers):**
```bash
docker system prune -a -f        # Removes unused images, containers, networks
```

**Docker build cache (separate — accumulates large amounts from CI/builds):**
```bash
docker builder prune -f          # Remove all build cache
docker builder prune -f --all    # Aggressive: remove ALL cached build stages
```

**Volume cleanup (confirm with user — may hold persistent data):**
```bash
docker volume prune -f           # Removes volumes not used by any container
```

**Typical savings:** 3-12 GB for images, 2-14 GB for build cache

**⚠️ Pitfall — Avoid `docker system prune -a` in automated scripts:** The `-a` flag removes ALL unused images, including ones that running containers might need after restart. If containers restart due to crashes/updates, they'll re-download images, consuming bandwidth and potentially filling disk again. Stick with `-f` (dangling only) for automated jobs.

### 1b. uv / pip Cache Cleanup

The `uv` Python package manager can accumulate massive caches (5-7 GB) from multiple Python version downloads and package archives:

```bash
# uv — removes stale Python version downloads + package wheel cache
uv cache prune 2>/dev/null || true

# More aggressive: remove entire uv cache (rebuilds on next install)
rm -rf ~/.cache/uv/

# pip HTTP cache
pip cache purge 2>/dev/null || rm -rf ~/.cache/pip/
```

**Typical savings:** 2-7 GB (uv), 100-500 MB (pip)

**⚠️ Pitfall — `uv cache prune` may not reduce `du` output immediately:** On some filesystems, `uv cache prune` marks space as reusable internally but doesn't release it to the OS. If `du -sh ~/.cache/uv/` shows the same size after prune, use `rm -rf ~/.cache/uv/` to fully reclaim space. The cache is non-essential — uv rebuilds it on next run.

**⚠️ Pitfall:** Docker volumes (`ollama`, `open-webui`, etc.) may contain AI models or user data. Always check before pruning volumes — ask the user or inspect first:

```bash
du -sh /var/lib/docker/volumes/*/_data/ 2>/dev/null | sort -rh
```

### 2. Rust Build Artifacts

```bash
find /root -type d -name "target" -path "*/rust/*" -o -type d -name "target" -path "*/rust_core/*" 2>/dev/null | while read d; do
  echo "Removing: $d ($(du -sh "$d" 2>/dev/null | awk '{print $1}'))"
  rm -rf "$d"
done
```

Or target specific projects:

```bash
rm -rf /root/liberty-reach/target
rm -rf /root/DADA-AI/rust_core/target
```

**Typical savings:** 1-5 GB per project

### 2b. Video Format Cleanup (Disk Reclamation)

When the user wants to identify and delete videos that don't match a specific format (e.g., "틱톡사이즈 아닌영상삭제" = delete non-TikTok-size videos):

```bash
# Step 1: Find all video files and check dimensions
find /root -maxdepth 3 -type f \( -name '*.mp4' -o -name '*.webm' -o -name '*.mov' \) \
  -not -path '/root/.hermes/*' -not -path '*/node_modules/*' 2>/dev/null \
  | while read f; do
      wh=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "$f" 2>/dev/null)
      echo "$wh $f"
    done

# Step 2: Classify by orientation (summarize)
#   width >= height = horizontal (NOT TikTok)
#   height > width = vertical (TikTok style)

# Step 3: Delete horizontal/square videos from specific directory
cd /path/to/videos && for f in *.mp4; do
  [ -f "$f" ] || continue
  wh=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "$f" 2>/dev/null)
  w=$(echo "$wh" | cut -d, -f1); h=$(echo "$wh" | cut -d, -f2)
  if [ -n "$w" ] && [ -n "$h" ] && [ "$w" -ge "$h" ] 2>/dev/null; then
    echo "DELETE ${w}x${h} $f"
    rm -f "$f"
  fi
done

# Step 4: Date-based cleanup (keep only today's files)
cd /path/to/videos && for f in *.mp4; do
  [ -f "$f" ] || continue
  mtime=$(stat -c %Y "$f")
  if [ "$mtime" -lt "$(date -d 2026-05-28 +%s 2>/dev/null)" ] 2>/dev/null; then
    echo "DELETE $(date -d @$mtime +%Y-%m-%d) $f"
    rm -f "$f"
  fi
done
```

**Korean commands:**
- `틱톡사이즈 아닌영상삭제` → "delete videos that aren't TikTok size (vertical 9:16)"
- `오늘 드라마 아니면 삭제` → "keep only today's files, delete rest"

**Pitfalls:**
- Always first count/summarize what would be deleted before mass deletion
- `ffprobe` on hundreds of files takes time — use a script with a loop, not one-by-one calls
- **`h264/` subdirectory trap:** After deleting horizontal videos from the main directory, always check for `*/h264/*` subdirectories — these are re-encoded duplicates that also contain horizontal versions of the same content. Delete them too.
- When user says `usadisk_downloads는 건들지 말고` (don't touch usadisk_downloads), respect that — those are pending pipeline uploads
- **User says "All delete"** — This user prefers comprehensive action. After you find and categorize non-compliant files, the user may say "All delete" (모두 삭제). Execute immediately without asking for per-directory confirmation. Delete across all directories (project fixtures, pub-cache samples, Docker-mounted media — everything non-essential). The only exception is actively-pipelined data (pending uploads).

### 3. Temp Files & Stale Downloads

```bash
# Large temporary files/archives
rm -rf /tmp/hsp-update-*          # Suspected update packages
rm -rf /tmp/flutter.tar.xz        # Flutter SDK archive (already extracted)
rm -rf /tmp/node-compile-cache    # Node build cache
rm -f /tmp/*.deb                  # Stale .deb packages
```

Check before mass deletion:

```bash
ls -lhS /tmp/ | head -20          # Show /tmp sorted by size
```

**⚠️ Pitfall:** Some /tmp files may belong to running processes. Only delete large, obviously stale files (archives, old updates).

### 3b. Project-Level Python Virtual Environments

Python venvs in project directories can accumulate massive sizes (2-7 GB each) from PyTorch, CUDA, and ML dependencies. These are common space hogs on development servers and are **safe to remove** if the project isn't actively being worked on — the venv can be recreated with `pip install -r requirements.txt` or `uv sync`.

**Check for large project venvs:**
```bash
# Find all venv/.venv directories and sort by size
find /root -maxdepth 4 \( -name "venv" -o -name ".venv" \) -type d 2>/dev/null \
  | while read v; do du -sh "$v" 2>/dev/null; done | sort -rh | head -10
```

**Typical findings (from real server):**
| Path | Size | Status |
|------|------|--------|
| `/root/srt-generator/venv` | 5.0 GB | ❌ Single-script project, safe to delete |
| `/root/.hyperspace/agent/autoresearch/.venv` | 6.9 GB | ⚠️ Active AI research agent — check first |
| `/root/LiveTranslate/venv` | 1.4 GB | ⚠️ May be active |
| `/root/dada-super-agent/.venv` | 1.1 GB | ⚠️ May be active |

**Decision guide:**
- **Check if the process is running:** `ps aux | grep <project> | grep -v grep` — if the project's process is active, keep the venv.
- **Check project complexity:** If it's a single Python script (not a full app with dependencies), the 5GB venv is almost certainly dead weight — delete it.
- **Check last modified time:** `ls -lt <project-dir>/` — if the project hasn't been touched in months, the venv is safe to remove.

**Cleanup command:**
```bash
# Remove a specific project venv (safe: recreatable)
rm -rf /path/to/project/venv
rm -rf /path/to/project/.venv
```

### 4. APT & Package Cache

```bash
apt clean -qq                     # Remove downloaded .deb packages
apt autoremove -y -qq             # Remove unused dependencies
```

**Typical savings:** 200-500 MB

### 5. Snap Package Management

```bash
# Check installed snaps
snap list

# Check cache size
du -sh /var/lib/snapd/cache/
rm -rf /var/lib/snapd/cache/*     # Clear snap cache

# Remove unused snaps (e.g., Flutter snap if /opt/flutter is used instead)
snap remove flutter               # Confirm with user first!
snap remove <other-unused-snap>
```

**⚠️ Pitfall:** Some snaps may be actively used. Check `which flutter` before removing Flutter snap — if it points to `/opt/flutter/bin/flutter`, the snap is unused.

### 6. Flutter Snap Data

If Flutter snap was removed but data remains:

```bash
rm -rf /root/snap/flutter
rm -rf /var/lib/snapd/snapshots/*
```

**Typical savings:** 3-4 GB

### 7. Android SDK (Duplicate Copies / Unused SDK)

Flutter may reference `/opt/android-sdk` but an old copy might exist elsewhere:

```bash
# Check which SDK Flutter uses
flutter config --list | grep android-sdk

# If /root/android-sdk exists but Flutter uses /opt/android-sdk:
rm -rf /root/android-sdk
```

**Check `/opt/android-sdk` separately** — this is a full Android SDK installation (~4-5GB) that may be safe to remove if Flutter builds aren't actively needed:

```bash
du -sh /opt/android-sdk/* 2>/dev/null | sort -rh
# The NDK subdirectory (ndk/) is often the largest at ~4GB
```

**⚠️ Pitfall — Verify Flutter project activity before removing:** Check if any project in `/home/` or `/root/` has `pubspec.yaml` with Android platform support, or if the Flutter app directory contains an `android/` folder. If there are no Flutter builds happening, the SDK is safe to remove. Re-install later with `sdkmanager` if needed.

**Typical savings:** 4-5 GB (mostly NDK on modern setups)

### 8. AI Models

Check for unused ML model files:

```bash
# LocalAI
ls -lh /root/localai/models/*.gguf 2>/dev/null
systemctl is-active localai 2>/dev/null || pgrep -f "localai" || echo "LocalAI not running"

# Ollama
ollama list 2>/dev/null
```

**⚠️ Pitfall:** Always verify the service isn't running before removing model files:

```bash
ss -tlnp | grep 8081              # LocalAI default port
pgrep -f localai
```

### 9. Build Artifacts & Generated Files

```bash
# Flutter build directory (can be rebuilt)
rm -rf /root/DADA-AI/flutter_app/build/

# Python __pycache__
find /root -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null

# Node modules (can be reinstalled)
# rm -rf /root/*/node_modules       # Only if user confirms
```

### 9b. Abandoned Project Directories (Clone/Prototype Cleanup)

Development servers often accumulate abandoned clone repos, tutorial projects, and discarded prototypes. These are distinct from active projects and are safe to remove once confirmed unused.

**Common patterns to look for (from real server):**
| Pattern | Example directories |
|---------|-------------------|
| FoodPanda clones | `FoodPanda-Clone*`, `Flutter-Food-Panda-Ui-Clone` |
| Ride-hailing clones | `indriver_clone` |
| Dating app clones | `Complete-Dating-App` |
| Travel planning clones | `trivago_clone`, `Staywise-AI-Travel-Planner` |
| Food delivery clones | `doz-app`, `enatega` |
| Gaming clones | `LuckyWheel_app` |

**Detection:**
```bash
# Find large, old-looking project directories (modifed >14 days ago, >50MB)
find /root -maxdepth 2 -type d -mtime +14 -size +50M 2>/dev/null | sort
```

**Decision guide:**
- **Check if Docker containers are running:** `docker ps | grep <project>` — if no containers, likely abandoned.
- **Check git remote origin:** `cd <dir> && git remote -v 2>/dev/null` — tutorial/fork repos often point to generic upstream.
- **Check last modification:** `ls -lt <dir>/` — projects untouched for weeks are safe removal candidates.
- **Ask only if ambiguous** — for multiple obvious clones (e.g., 5 FoodPanda variants), delete all without asking.

**Cleanup:**
```bash
# Remove confirmed abandoned projects
rm -rf /root/trivago_clone /root/Complete-Dating-App /root/indriver_clone
```

### 10. Log Files

```bash
# Rotate/truncate large logs
find /var/log -type f -name "*.log" -size +100M -exec truncate -s 0 {} \; 2>/dev/null
find /root -type f -name "*.log" -size +100M -exec truncate -s 0 {} \; 2>/dev/null
```

## Verification After Cleanup

```bash
# Confirm space reclaimed
df -h /

# Show biggest remaining directories
du -sh /root/*/ 2>/dev/null | sort -rh | head -10
```

## Procedure Template

When the user reports low disk space, follow this order:

```
1. df -h                          → Assess severity
2. du -sh /root/* /var/* /tmp/*   → Find culprits
3. docker system df               → Check Docker waste
4. Check each cleanup section above in order of potential savings
5. Confirm with user before destructive operations (volume prune, snap remove, model deletion)
6. df -h                          → Verify savings
```

### 갑자기 디스크가 찼을 때 (Sudden Disk Full)

When user says "갑자기 하드공간이 찬이유?" — check in this order:

```bash
# 1. Is a download actively running?
ps aux | grep -iE 'wget|curl|aria2|yt-dlp|youtube-dl|ffmpeg|dd|download|usadisk'

# 2. Known big directories (fast check, avoids du timeout)
du -sh /root/.gradle /root/.local /root/.hyperspace /root/.hermes /root/.openclaw

# 3. Docker images & logs
docker system df
ls -lh /var/lib/docker/containers/*/*-json.log 2>/dev/null | sort -k5 -rn | head -10

# 4. System logs
ls -lh /var/log/syslog /var/log/kern.log

# 5. inode exhaustion
df -i /
```

**Common patterns on this server:**
- USADISK pipeline downloading to /root/Downloads/ (root partition) — move completed files to /data/ or S3
- Gradle cache (~14G), pnpm store (~7G) — long-term accumulation
- Docker images (21G) — many active, `prune -a` may not help much
- Hermes state.db (711MB) — grows with session count

## Pre-Reboot Preparation

When the user says they need to upgrade/reboot the server, follow this checklist BEFORE the reboot to ensure all services come back automatically.

### Step 1: Check Docker Container Restart Policies

```bash
# Show restart policies for ALL containers
docker inspect --format='{{.Name}} → {{.HostConfig.RestartPolicy.Name}}' $(docker ps -aq)
```

**Fix containers with `no` policy:**
```bash
docker update --restart=always <container_name>
# Common candidates: marqo, marqo-os often have "no" policy by default
```

Minimum recommended policies:
| Policy | When to use |
|--------|------------|
| `always` | Core services (Marqo, API servers) |
| `unless-stopped` | Stateful services (databases, CouchDB) |

### Step 2: Verify systemd Services Auto-Start

```bash
# Check which services are enabled
systemctl list-unit-files --type=service | grep enabled

# Verify critical services
for svc in docker containerd caddy; do
  echo -n "$svc: "; systemctl is-enabled $svc
done
```

### Step 3: Check Hermes Gateway (user systemd)

Hermes gateway may run as a **user-scoped systemd service** (at `~/.config/systemd/user/`). Ensure it's enabled AND that `loginctl enable-linger` is set so it starts at boot:

```bash
# Check if the service exists
ls ~/.config/systemd/user/*-gateway.service

# Enable it
systemctl --user enable <name>.service

# CRITICAL: Enable linger so user services start at boot without login
loginctl enable-linger root

# Verify
systemctl --user is-enabled <name>.service
```

**Why linger?** Without `loginctl enable-linger`, user systemd services only start when the user logs in. After reboot with SSH auto-reconnect, the service starts — but if no one SSHes in, the service stays dead. Linger makes it behave like a system-level service.

### Step 4: Save PM2 Process List

```bash
# Ensure all processes are in the PM2 list
pm2 save --force

# Verify PM2 startup is configured for systemd
pm2 startup
# Should show "Platform systemd" and be installed
```

### Step 5: Check for Port Conflicts (Pre-Reboot)

Identify services that compete for the same ports. The most common conflict is **Tailscale serve vs Caddy on port 443**:

```bash
# Does Tailscale serve use port 443?
tailscale serve status 2>/dev/null
# If it shows a proxy rule on port 443, this will conflict with Caddy after reboot

# Who gets port 443 first after reboot depends on startup order.
# If Tailscale starts before Caddy → Caddy fails with "address already in use"
```

**⚠️ Pitfall:** Tailscale's `serve` feature binds port 443 by default. After a reboot, if Tailscale starts before Caddy, Caddy will fail with `listen tcp :443: bind: address already in use`. The Tailscale process is already holding the port.

**Resolution if this conflict occurs after reboot:**
```bash
# Temporarily disable Tailscale serve (frees port 443)
tailscale serve off
sleep 1
systemctl restart caddy

# Verify
systemctl is-active caddy
# → active
```

**Long-term fix options:**
1. Keep Tailscale serve off (if tailnet proxy isn't needed)
2. Move Tailscale serve to a different port
3. Run Caddy on port 443 and have Tailscale proxy to Caddy instead

### Step 6: Final Summary Before Reboot

Report to the user in this format:

```
## ✅ 재부팅 준비 완료

| 서비스 | 방식 | 상태 |
|--------|------|------|
| 🐳 Docker + containerd | systemd enabled | ✅ |
| 🌐 Caddy | systemd enabled | ✅ |
| 🔍 Marqo / Marqo-OS | Docker restart: always | ✅ |
| 🗄️ DB 컨테이너 | Docker restart: always/unless-stopped | ✅ |
| 🤖 Hermes Gateway | user systemd + linger | ✅ |
| ⚡ OpenClaw / OpenCode / DADA | PM2 saved | ✅ |
```

Note any discovered issues (e.g., "Marqo restart policy was 'no', fixed to 'always'") and confirm the user is ready to proceed.

---

## Post-Reboot Verification

When the user reboots the server and needs confirmation everything came back cleanly, run this consolidated check:

### Step 1: PM2 Services

```bash
# 1. List all managed services
pm2 list

# 2. Check for abnormal restart counts (spike = conflict)
#    Any service with restarts > 5 in < 1h needs investigation

# 3. Check individual service logs for errors
pm2 logs <name> --lines 5 --nostream

# 4. Verify PM2 save is current
pm2 save --force   # Re-save to capture any process additions/changes
```

**⚠️ Pitfall:** A service showing "online" in PM2 but with a high restart counter (70+) means the PM2 process is alive but its child keeps crashing. Always check `restarts` column, not just `status`.

### Step 2: Port Availability

```bash
# All ports that should be listening after reboot
for port in 80 443 4096 8000 8643 18789; do
  echo -n "Port $port: "
  ss -tlnp | grep -q ":$port " && echo "✅" || echo "❌"
done
```

### Step 3: systemd --user Service Conflicts

**Check for hidden interfering services that may have auto-started:**
```bash
systemctl --user list-units --type=service --state=running 2>/dev/null | grep -E "openclaw|opencode|hermes|gateway"
```

If any are found, they conflict with PM2-managed versions. See "PM2 vs systemd --user Service Conflicts" below for resolution.

### Step 4: Individual Service Health

```bash
# OpenCode API (4096)
curl -s -o /dev/null -w "%{http_code}" http://localhost:4096/ 2>/dev/null

# DADA-AI Hermes Backend (8000)
curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health 2>/dev/null

# OpenClaw Gateway (18789)
curl -s -o /dev/null -w "%{http_code}" http://localhost:18789/ 2>/dev/null

# Hermes API Server (8643)
curl -s -o /dev/null -w "%{http_code}" http://localhost:8643/health 2>/dev/null

# Caddy web server
systemctl is-active caddy
```

### Step 5: Firewall Check

```bash
ufw status | grep -E "8643|8000|4096|18789"
```

### Step 6: External Accessibility

For services that need to be reachable from outside:
```bash
curl -s -m 5 http://<PUBLIC_IP>:<PORT>/health
```

**⚠️ Pitfall:** A service may pass all local checks (port listening, local curl 200) but be unreachable externally due to UFW. Always verify with the external IP when the user reports connectivity issues from their laptop.

### Report Template

```markdown
| Service | Port | Local | External |
|---------|------|-------|----------|
| Caddy   | 80/443 | ✅/❌ | ✅/❌ |
| OpenCode | 4096 | ✅/❌ | N/A |
| DADA-AI Backend | 8000 | ✅/❌ | ✅/❌ |
| Hermes API | 8643 | ✅/❌ | ✅/❌ |
| OpenClaw | 18789 | ✅/❌ | N/A |
```

## Process & Port Management

When checking server health and finding services that won't respond, follow this sequence to identify and resolve stuck processes.

### Diagnostic Steps

```bash
# 1. Find what's listening on a specific port
ss -tlnp | grep <PORT>

# 2. Show ALL listening ports (services overview)
ss -tlnp

# 3. Show all Python processes
ps aux | grep python

# 4. Check if a process is truly stuck (zombie/uninterruptible)
ps aux | grep -w Z    # Zombie processes
ps aux | grep -w D    # Uninterruptible sleep
```

### Resolving Stuck Processes

```bash
# Graceful kill first
kill <PID>

# Force kill if unresponsive (SIGKILL)
kill -9 <PID>

# If port still shows in use after kill (CLOSE_WAIT/TIME_WAIT):
# Wait a few seconds — kernel releases ports on its own
# Or check with lsof for orphaned connections
lsof -i :<PORT>
```

### Restart After Kill

```bash
# After killing a stuck process, check before restarting:
# 1. Is the port free?
ss -tlnp | grep <PORT>      # Should return nothing

# 2. Are any dependency services running?
#    (e.g., database, Redis, AI model server)

# 3. Start the service
systemctl start <service>    # If managed by systemd
# OR
cd /path/to/project && ./start.sh
# OR
nohup python server.py &     # For simple setups

# 4. Verify it's listening
ss -tlnp | grep <PORT>

# 5. Health check
curl -s http://localhost:<PORT>/health
```

### Adding Python / Non-Node.js Services to PM2

PM2 defaults to running scripts as Node.js processes. If you pass a Python path like `pm2 start /path/to/uvicorn`, PM2 tries to `require()` it as a Node module and fails with:

```
SyntaxError: Unexpected identifier 'uvicorn'
    at compileSourceTextModule (node:internal/modules/esm/utils:318:16)
```

**Fix: Wrap the command in a shell script and point PM2 at the script.**

```bash
# 1. Create a shell script wrapper
cat > /path/to/project/start.sh << 'SCRIPT'
#!/usr/bin/env bash
cd "$(dirname "$0")"
exec ./venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
SCRIPT

chmod +x /path/to/project/start.sh

# 2. Start via PM2
pm2 start /path/to/project/start.sh --name my-python-service

# 3. Verify
sleep 5
ss -tlnp | grep <PORT>          # Should show uvicorn/python3 listening
curl -s http://localhost:<PORT>/health
```

**Key details:**
- The `exec` in the script replaces the bash process with the Python one, keeping the process tree clean
- `cd "$(dirname "$0")"` ensures relative imports work from the project root
- PM2 does NOT need `--interpreter` when using a shell script — it treats `.sh` as a regular executable
- The PM2 row shows the shell script path as `script` and the actual uvicorn Python process will appear under different PIDs

**Verification:** After starting, check:
1. `pm2 list` — status should be "online", not in restart loop
2. `ss -tlnp | grep <PORT>` — should show `python3` or `uvicorn` as the listening process
3. `tail -3 /root/.pm2/logs/<name>-error.log` — should be empty

**⚠️ Pitfall:** If you try `pm2 start <python_binary> -- <args>`, PM2 interprets `<python_binary>` as a Node.js script and fails. The shell script wrapper is the reliable workaround (tested on PM2 v6.0.14).

**⚠️ Pitfall — `uvicorn --workers N` with N>1 causes crash-loop under PM2:** When uvicorn runs under PM2 with `--workers 2` (or any N>1), PM2 forks the shell wrapper once, but uvicorn spawns N child workers that all try to bind the port. On PM2 restart, the old workers linger while new ones start, causing "Address already in use" errors. PM2 sees the crash, restarts again, and the cycle repeats — generating 1000+ restarts rapidly. **Fix: always use `--workers 1`** when uvicorn is managed by PM2 in fork mode. For concurrency, rely on uvicorn's async I/O (single worker handles many connections) or run multiple PM2 instances on different ports behind a load balancer.

**⚠️ Pitfall — Port conflict in start.sh with PM2:** The original pattern `exec ./venv/bin/uvicorn ...` without a pre-flight port-check causes 3000+ crashes when a stale process holds the port. **Fix:** Add a kill-stale-procs step in start.sh:

```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PORT=8000
if lsof -ti :$PORT &>/dev/null; then
    echo "[start.sh] Port $PORT in use — killing stale process."
    lsof -ti :$PORT | xargs kill -9 2>/dev/null || true
    sleep 1
fi
exec ./venv/bin/uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1
```

---

## Infrastructure Security Hardening

When the user says "서버 보안 체크" / "security check" / "check server security", this is a distinct class of work from routine maintenance. It covers **proactively auditing and hardening** the server's attack surface — ports, services, SSH, database bindings, credentials, and monitoring.

**Approach: Discovery → Assess → Harden → Verify**

**User preference (Danang):** When the user says "두개다 실행" (run both/all), they want **comprehensive parallel action**, not sequential question-asking. Execute all identified hardening steps simultaneously and report results. Only ask questions when a decision has irreversible consequences (e.g., disabling password auth before verifying SSH keys work).

### SSH Log Analysis (Auth Log)

Before hardening, analyze who's attacking and who's accessing:

```bash
# Count failed vs accepted attempts
grep -c "Failed password" /var/log/auth.log
grep -c "Accepted password" /var/log/auth.log

# Top attacking IPs
grep "Failed password" /var/log/auth.log | grep -oP 'from \K[\d.]+' | sort | uniq -c | sort -rn | head -10

# Successful logins + origin IPs
grep "Accepted password" /var/log/auth.log | grep -oP 'from \K[\d.]+' | sort | uniq -c | sort -rn | head -10

# IP geolocation via ipinfo.io (free, no key needed)
for ip in <IP1> <IP2> <IP3>; do
  echo "$ip: $(curl -s https://ipinfo.io/$ip/json 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'{d.get(\"country\",\"?\")} {d.get(\"city\",\"?\")} {d.get(\"org\",\"?\")}')")"
done

# ISP/ASN lookup for a suspicious IP range
whois <IP> | grep -i "descr\|org-name\|country\|netname"
```

**⚠️ Pitfall — VNPT/dynamic IP noise:** Multiple "Accepted password" entries from the same ISP (e.g., VNPT Vietnam) are likely the same user connecting from different dynamic IPs, not separate attackers. Don't auto-ban them without checking.
**⚠️ Pitfall — auth.log IPs via SSH pipe for remote servers:** When checking auth.log on a remote server (e.g., 110 서버), pipe the grep through SSH. Use `zcat` if logs are rotated:
```bash
ssh root@<REMOTE_IP> "zcat /var/log/auth.log.*.gz 2>/dev/null | grep -c 'Failed password'; grep -c 'Failed password' /var/log/auth.log.1 2>/dev/null; grep -c 'Failed password' /var/log/auth.log"
```
**⚠️ Pitfall — Multi-server expectation after hardening:** When the user asks "모든서버에 적용했어?" (did you apply to all servers?), they expect ALL their known servers to be hardened simultaneously. After completing one server, proactively ask if there are more servers to apply the same changes to, or list known servers and confirm. Don't assume one server is sufficient.

Then apply fixes based on findings.

### Quick Hardening Sequence

For a rapid (5-10 min) security fix across one or more servers:

```bash
# 1. Inventory all exposed ports
ss -tlnp | grep LISTEN

# 2. Check current firewall rules
ufw status numbered

# 3. Check SSH config
grep -E "PermitRootLogin|PasswordAuthentication" /etc/ssh/sshd_config

# 4. Check databases bound to 0.0.0.0
ss -tlnp | grep -E ':5433\b|:5432\b|:3306\b|:27017\b' | grep '0.0.0.0:'

# 5. Check fail2ban
fail2ban-client status sshd 2>/dev/null || echo "Not installed"

# 6. Check if internal dev tools (OpenCode, OpenClaw, Hermes API, etc.)
#    are accidentally exposed via reverse proxy or firewall
#    - OpenCode usually runs on localhost:4096 (should NOT be on 0.0.0.0)
#    - Check Caddy/nginx for reverse proxy rules pointing to internal tools
grep -r "reverse_proxy" /etc/caddy/ 2>/dev/null | grep -v "localhost\|127.0.0.1"
```

Then apply fixes based on findings.

### Tailscale-Only SSH Access

When SSH should only be accessible through the Tailscale network (not from the public internet):

**Approach: UFW interface-based restriction (not IP binding)**

This is preferred over `sshd_config ListenAddress` because it's easier to revert and doesn't interfere with socket activation:

```bash
# 1. Remove the public SSH rule from UFW
ufw delete limit 22/tcp

# 2. Ensure Tailscale interface is already allowed (full access)
ufw allow in on tailscale0 comment 'Tailscale full access'

# 3. Verify — Tailscale IP should work, public IP should not
timeout 3 bash -c 'echo >/dev/tcp/100.X.X.X/22 && echo "Tailscale: OK"' 2>/dev/null || echo "Tailscale: FAIL"
timeout 3 bash -c 'echo >/dev/tcp/<PUBLIC_IP>/22 && echo "Public: STILL OPEN"' 2>/dev/null || echo "Public: ✅ blocked"
```

**Check Tailscale IP and connected devices:**
```bash
tailscale ip -4          # Server's Tailscale IP
tailscale status         # Connected devices in tailnet
```

**⚠️ Pitfall — Self-test shows public IP as open but it's actually blocked:** When testing from the server itself using its own public IP (e.g., `185.55.243.225`), Linux routes through the loopback interface (`lo`) which UFW always allows. External traffic IS blocked — the self-test is misleading. Only test from a different machine.

### Multi-Server Tailscale Rollout (Full Workflow)

When hardening multiple servers to Tailscale-only SSH, this is the end-to-end flow:

**Phase 1: Discover servers** — Check the Obsidian vault for server inventory (`서버 인프라 (Server Infra).md`) and identify all servers the user operates. Use session_search() for prior context.

**Phase 2: Parallel fail2ban hardening** — Apply fail2ban to all remote servers simultaneously via delegate_task (up to 10 in parallel). Each server gets: jail.local (7-day ban, sshd-ddos, recidive), PasswordAuthentication=no, UFW 22 LIMIT. Use direct SSH (public IP) for this.

**Phase 3: Install Tailscale on each** — Install via official script (`curl -fsSL https://tailscale.com/install.sh | sh`). Do all servers in parallel.

**Phase 4: Run `tailscale up` and capture auth URLs** — Each server prints a unique URL like `https://login.tailscale.com/a/<code>`. Present all URLs to the user for one-shot authentication.

**Phase 5: Verify tailnet** — Once the user authenticates all, run `tailscale status` from any server. All servers should show as `active; direct <IP>` — if any show as idle or offline, the user needs to re-auth.

**Phase 6: Lock down SSH to Tailscale-only** — For each server:
```bash
# 1. Add tailscale0 UFW rule FIRST (so traffic through tailscale is allowed)
ufw allow in on tailscale0 comment 'Tailscale full access'

# 2. THEN remove public SSH access
ufw delete limit 22/tcp

# 3. Reconnect IMMEDIATELY via Tailscale IP to verify
ssh root@<TAILSCALE_IP>
```
**⚠️ Pitfall — UFW rule deletion order matters:** Always add the tailscale0 allow rule BEFORE deleting the public 22/tcp rule. If you delete the public rule first and the SSH session drops before adding the tailscale0 rule, you're locked out. Existing SSH sessions survive UFW changes (established connections persist), but NEW connections from the same terminal session would fail if the rule isn't in place.

**⚠️ Pitfall — UFW `delete limit 22/tcp` drops your SSH connection mid-task:** When you delete the public SSH UFW rule while connected via SSH through that same interface, the terminal command itself may **time out** because the underlying UFW operation briefly resets connection state tracking. The `ufw delete limit 22/tcp` command may appear to "hang" (command times out at 15-30s) after the rule is actually deleted. If you haven't added the tailscale0 allow rule first, you must reconnect via the Tailscale IP to add it. Workaround: run the two operations in a single SSH command, or connect via Tailscale IP before making UFW changes.

**Phase 7: Confirm all servers connected** — Present final summary:
```
| Server | Hostname | Tailscale IP | Status |
|--------|----------|--------------|--------|
| 225    | privseai | 100.92.78.41 | ✅     |
| 110    | p2p      | 100.116.169.93 | ✅   |
| VPS3   | vps-...  | 100.87.68.4  | ✅     |
```

**⚠️ Pitfall — User's IP may be blocked from the old DENY rules:** If you previously added `ufw deny from <IP>` for attacker IPs and the user's dynamic IP changed into that range, they'll be blocked completely (DENY affects ALL ports). Check UFW DENY rules before finalizing the rollout.

**⚠️ Pitfall — The "두개다 실행" pattern (multi-server parallel execution):** When user says "두개다 실행" (run both/all) or "모든서버에 적용했어?" (did you apply to all?), they expect parallel work on ALL known servers. Don't do one server then ask about the next — use delegate_task for parallel execution and report the batch result.

**⚠️ Pitfall — User needs Tailscale on their device:** Before removing public SSH access, verify the user has Tailscale installed on their connecting device and can reach the server's Tailscale IP.

**⚠️ Pitfall — ISP blocks high ports:** If you change SSH port (e.g., 22→23456), some ISPs (VNPT, mobile networks, corporate firewalls) block non-standard ports. Always keep port 22 as a fallback until the user confirms the new port works:

```bash
# Multi-port approach: sshd_config
sed -i 's/^Port 23456/Port 23456\nPort 22/' /etc/ssh/sshd_config

# Socket drop-in (Ubuntu 24.04+)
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

Remove port 22 only after the user confirms they can connect via the new port or Tailscale.

### Full Procedure

For the complete step-by-step hardening workflow — firewall reset, SSH key-only, fail2ban, database binding fix, .env permissions, PM2 log rotation, and multi-server pattern — see **`references/infrastructure-security-hardening.md`**.

That reference includes:
- Real-world before/after comparison (96 UFW rules → 4)
- SSH pipe pattern for multi-server remote hardening
- Common dangerous exposures table (PostgreSQL, SMTP, Ollama, Syncthing, etc.)
- Verification checklist

### Troubleshooting: Backend Unreachable After Firewall Reset

If a backend service stops responding from the outside after UFW cleanup:

```bash
# 1. Is the service still running locally?
curl -s http://localhost:<PORT>/health

# 2. Is UFW blocking the port? (temporarily allow from your IP)
ufw allow proto tcp from <YOUR_IP> to any port <PORT>

# 3. Better: route through Caddy (443)
#    Add a reverse_proxy rule in Caddyfile instead of opening UFW.
```

**Rule of thumb:** No service should be directly accessible on a custom port. All public traffic should enter through Caddy (443). Exceptions: SSH (rate-limited) and Tailscale.

---

## PM2 vs systemd --user Service Conflicts

When a server is managed by BOTH PM2 and systemd --user for the same application, the two orchestrators race on restart. This typically manifests as:

**Symptom:** PM2 shows `restarts: N` (N=70+ in hours), the service status is "online" but the port is either not bound or bound by a DIFFERENT PID than PM2 expects. Each PM2 restart attempt fails because the systemd --user service is already holding the port.

```bash
# 1. Check PM2 restart count (spike = conflict)
pm2 list
# → restarts: 78 means the child can't stay up

# 2. Check which PID actually holds the port
ss -tlnp | grep <PORT>
# → PID may differ from PM2's listed PID

# 3. Identify the conflicting process
ps -p <PID> -o pid,args --no-headers
# → e.g. "/usr/bin/node ... openclaw ... gateway --port 18789"

# 4. Find who started it (parent PID)
ps -o ppid -p <PID> --no-headers | xargs ps -o args --no-headers -p
# → ppid=1017 = /usr/lib/systemd/systemd --user  → systemd --user service!

# 5. List user-scoped systemd services
systemctl --user list-units --type=service --state=running 2>/dev/null | grep -i <name>
# → e.g. "openclaw-gateway.service ... active running"

# 6. Stop and disable the systemd --user service
systemctl --user stop openclaw-gateway.service
systemctl --user disable openclaw-gateway.service
# → Removes symlink from ~/.config/systemd/user/default.target.wants/

# 7. Restart the PM2 version
pm2 restart openclaw-gateway --update-env
```

**Diagnosis checklist when you see a high restart count in PM2:**

- `ss -tlnp | grep <PORT>` — Does a different PID hold the port?
- `ps -p <PID> -o ppid= | xargs ps -o args= -p` — Who spawned that PID?
- `systemctl --user list-units --type=service --state=running` — Is there a user-scoped systemd service?
- `pm2 logs <name> --lines 10 --nostream` — Does the error log say EADDRINUSE repeatedly?

**Root cause:** The application was previously installed with `systemctl --user enable` (common for OpenClaw, some self-contained npm packages) which creates an auto-start service in `~/.config/systemd/user/default.target.wants/`. When PM2 was later added as the management layer, the old systemd --user service was never disabled. On reboot, both start simultaneously — systemd --user wins the port race, PM2's child gets EADDRINUSE and goes into a restart loop.

**Resolution:**
1. Identify the systemd --user service name: `systemctl --user list-units --type=service --state=running | grep <app>`
2. Stop it: `systemctl --user stop <service>`
3. Disable auto-start: `systemctl --user disable <service>`
4. Kill any ghost processes still holding the port: `kill -9 <PID>`
5. Restart the PM2-managed version: `pm2 restart <name> --update-env`
6. Verify: `ss -tlnp | grep <PORT>` shows the PM2 PID, and `pm2 list` shows `restarts: 0`

**⚠️ Pitfall:** `pm2 delete <name>` does NOT kill the child process. If a service was previously started via PM2, then deleted, the child may still be running. Always check with `ps aux | grep <name> | grep -v grep` AND `ss -tlnp | grep <PORT>` after PM2 operations.

**⚠️ Pitfall:** After disabling the systemd --user service and restarting PM2, the `restarts` counter in PM2 may still show a high number (it's cumulative). What matters is that the process stays up after the fix. Check `uptime` column — if it's steadily increasing, the conflict is resolved.

## UFW / Firewall Management

When setting up a new service that listens on a custom port, check UFW FIRST:

```bash
# Check if port is allowed
ufw status | grep <PORT>

# Allow a port
ufw allow <PORT>/tcp comment 'Service description'

# Allow from specific IP range only (e.g. Cloudflare)
ufw allow proto tcp from 173.245.48.0/20 to any port <PORT>

# Verify
ufw status numbered | grep <PORT>
```

### Pitfalls

- **UFW DENY vs LIMIT:** `ufw deny from <IP>` blocks ALL traffic from that IP to ALL ports, not just SSH. If you deny an IP, it can't reach any service on the server. Don't accidentally ban your own ISP's IP range — check with `whois <IP>` first before denying.
- **Localhost curl succeeds, external curl fails** → 90% chance it's UFW blocking. Check `ufw status`.
- `ss -tlnp` shows `*:PORT` listening → service is bound to all interfaces. If still unreachable, firewall is the culprit.
- UFW rules are **not automatically added** when you start a new service. Always add the firewall rule explicitly.
- After `ufw reload`, existing connections are NOT dropped — it only affects new connections.
- **UFW accumulates dangerous rules over time.** A server with 50+ UFW rules almost certainly has PostgreSQL, Syncthing, rclone, or debug ports open to Anywhere. Periodically reset to minimal (SSH + HTTP + HTTPS only) and re-add only what's needed via Caddy reverse proxy.

### Related Skills

For setting up new web-accessible admin tools (install → systemd → Caddy proxy → UFW), see the `web-admin-service` skill.

## OpenClaw Gateway Management

OpenClaw Gateway is an AI agent routing service that bridges Telegram, OpenAI-compatible APIs, and coding agents via ACP (Agent Communication Protocol). It runs as a Node.js process and is typically managed via PM2 on this server.

### Architecture

```
Telegram Bot ──► OpenClaw Gateway (:18789) ──► Model Provider (opencode-go)
                     │
                     └── Control UI (:18789/web)
```

- **Gateway port:** 18789 (local loopback, REST API + WebSocket)
- **Internal port:** 18791 (auxiliary, internal use)
- **Config:** `~/.openclaw/openclaw.json`
- **State dir:** `~/.openclaw/`
- **Process:** `node /usr/lib/node_modules/openclaw/dist/index.js`

### Quick Status

```bash
# Gateway health
curl -s http://localhost:18789/health
# → {"ok":true,"status":"live"}

# Listening ports
ss -tlnp | grep node

# Process info
ps aux | grep "openclaw/dist" | grep -v grep

# Recent logs
tail -20 ~/.openclaw/gateway.log 2>/dev/null
```

### Restart the Gateway

```bash
# 1. Kill the old process
pkill -f "node.*openclaw/dist" 2>/dev/null
sleep 2

# 2. Verify port is free
ss -tlnp | grep 18789  # Should return nothing

# 3. Start fresh (background)
nohup node /usr/lib/node_modules/openclaw/dist/index.js > ~/.openclaw/gateway.log 2>&1 &

# 4. Wait and verify
sleep 8
ss -tlnp | grep 18789 && curl -s http://localhost:18789/health
# → Should show port listening and {"ok":true,"status":"live"}
```

**⚠️ Pitfall — Graceful reload (`kill -USR2`) may hang:** Sending SIGUSR2 to the gateway process to trigger a reload can cause the process to exit entirely without restarting. The process may not use the expected shutdown sequence, leaving the port free but no replacement process starting. Always verify after a reload attempt. If unreachable, do a full kill+restart as above.

**⚠️ Pitfall — Aggressive respawn on kill:** The gateway may have a built-in respawn mechanism that immediately starts a new process after a kill. If you `pkill -9` and a new process appears within seconds, it's the respawn — and it may be crashed due to a config parse failure. Check `~/.openclaw/gateway.log` for the error. If stuck in a crash-loop (high CPU, no port), revert any recent config change and kill again.

### Config File

Location: `~/.openclaw/openclaw.json`

Key config sections:

```json
{
  "agents": {
    "defaults": {
      "model": { "primary": "opencode-go/deepseek-v4-flash" }
    }
  },
  "gateway": {
    "mode": "local",
    "port": 18789,
    "bind": "loopback",
    "auth": { "mode": "none", "token": "<token>" }
  },
  "channels": {
    "telegram": {
      "enabled": true,
      "botToken": "<token>",
      "groups": { "*": { "requireMention": true } }
    }
  }
}
```

**`requireMention: true`** — Bot only responds when @mentioned in group chats. Set to `false` to auto-respond to all messages (use with caution).

**Config changes require restart** — The gateway reads config only at startup. After editing `openclaw.json`, restart the process.

### Run an Agent Turn via CLI

```bash
openclaw agent --agent main --message "your question" --json
```

This returns JSON with `status`, `result.payloads[].text`, and `result.meta.usage` (token counts).

For delivery to Telegram:
```bash
openclaw agent --agent main --message "..." --channel telegram --deliver --json
```

### Telegram Bot

- **Bot token** stored in `openclaw.json` under `channels.telegram.botToken`
- **Bot responds when @mentioned** (`requireMention: true`)
- **Pending updates file:** `~/.openclaw/telegram/update-offset-default.json` (contains `lastUpdateId`)
- **Ingress spool:** `~/.openclaw/telegram/ingress-spool-default/` (temporary incoming message storage)

**Diagnosing stuck Telegram polling:**

```bash
# 1. Check the last processed update ID
cat ~/.openclaw/telegram/update-offset-default.json | python3 -c "import sys,json; print(json.load(sys.stdin).get('lastUpdateId', 'unknown'))"

# 2. Check pending updates from Telegram API
curl -s "https://api.telegram.org/bot<TOKEN>/getUpdates?offset=<LAST_UPDATE_ID+1>&timeout=5" | python3 -c "
import sys,json
d=json.load(sys.stdin)
results=d.get('result',[])
if results:
    print(f'{len(results)} pending updates')
    for r in results[:3]:
        print(f'  update_id={r[\"update_id\"]} message={r.get(\"message\",{}).get(\"text\",\"(non-text)\")[:60]}')
else:
    print('No pending updates — bot is up to date')
"

# 3. If there are pending updates and the bot isn't consuming them, restart the gateway
```

**⚠️ Pitfall — Gateway appears healthy but Telegram polling is stuck:** The process may pass health checks and show listening on :18789, but the Telegram long-polling loop is deadlocked. Pending messages accumulate at `getUpdates` but never get consumed. The only fix is a full kill+restart of the gateway process.

### PM2 Conflict Detection

If the gateway is managed by PM2 but shows a high restart count (70+) with no port binding:

```bash
# 1. Check if a systemd --user service is holding the port
systemctl --user list-units --type=service --state=running | grep openclaw

# 2. If found, stop and disable it
systemctl --user stop openclaw-gateway.service
systemctl --user disable openclaw-gateway.service

# 3. Restart PM2 version
pm2 restart <openclaw-name> --update-env
```

### Standard Port Reference

| Port | Service | Notes |
|------|---------|-------|
| 22 | SSH | Always open, rate-limited |
| 80, 443 | HTTP/HTTPS | Caddy web server |
| 4096 | OpenCode Server | Local AI coding agent API, pm2 managed |
| 5572 | rclone Web GUI | HTTP basic auth |
| 5573 | rclone WebDAV | Obsidian vault sync |
| 8384 | Syncthing GUI | Web UI |
| 8643 | Hermes Agent API Server | OpenAI-compatible API for Remote Hermes Desktop, auth via `Authorization: Bearer <key>` |
| 8000 | DADA-AI Hermes Server | Python FastAPI backend (uvicorn, pm2 managed) |
| 8501-8502 | Streamlit apps | Data importers |
| 8766 | Loops Feed API | Python video feed, pm2 managed |
| 18789 | OpenClaw Gateway | ACP agent delegation |

## Obsidian Vault Sync Health

When the user asks about Obsidian sync status ("옵시디언 동기화 체크"), check these components:

### Step 1: Identify Sync Services

```bash
# rclone WebDAV (serves vault for Obsidian app connectivity)
systemctl status rclone-webdav 2>/dev/null | head -10
# → Look for active (running) and the vault path

# Syncthing (if used for device-to-device sync)
systemctl status syncthing 2>/dev/null | head -10
```

### Step 2: Compare Vault Locations

```bash
# Check both directories and their contents
echo "=== rclone WebDAV path ==="
ls -la /var/sync/obsidian-vault/
echo ""
echo "=== Syncthing target path ==="
ls -la /root/obsidian-vault/
echo ""
echo "=== Diff ==="
diff /root/obsidian-vault/ /var/sync/obsidian-vault/ 2>/dev/null
```

### Step 3: Check for Actual Sync

```bash
# Syncthing device status
curl -s http://127.0.0.1:8384/rest/db/status 2>/dev/null | python3 -m json.tool 2>/dev/null || echo "Syncthing API unreachable (needs API key)"

# Check if syncthing has connected devices
grep -A3 "device" /root/.config/syncthing/config.xml 2>/dev/null | grep "name\|id=" | head -5

# rclone WebDAV connectivity
curl -s -o /dev/null -w "%{http_code}" http://localhost:5573/ 2>/dev/null
# → Should return 401 (auth required) = alive
```

### Pitfalls

- **Two different sync paths may have different content** — On this server, `/var/sync/obsidian-vault/` (rclone WebDAV source) and `/root/obsidian-vault/` (Syncthing folder) are **separate directories** that are NOT automatically synced to each other. Test with `diff` to see if they diverge.
- **Syncthing may have empty folder path** — If `<folder id=\"obsidian-vault\" path=\"\" />` (empty path), it won't sync anything. Check `path` attribute in `config.xml`.
- **No actual note files** — The vault may only contain `.stfolder` (Syncthing marker) and `README.md` with no actual notes. Ask the user where the real vault is (e.g., Windows laptop with Syncthing or Obsidian Sync).
- **`rclone serve webdav /var/sync/obsidian-vault`** — Check that the actual vault path matches what rclone serves. The rclone WebDAV service might serve a different directory than where Syncthing expects files.

When maintaining multiple servers, collect remote data via SSH pipe (no temp files):

```bash
# Create remote collector script as a local file
cat > /tmp/remote_collect.sh << 'SCRIPT'
#!/bin/bash
echo "HOST=$(hostname)"
echo "DISK=$(df -h / | awk NR==2{print $5} | tr -d '%')"
echo "UPTIME=$(uptime -p | sed 's/up //')"
echo "MEM=$(free -m | awk 'NR==2{printf \"%d/%dMB (%d%%)\", $3, $2, $3*100/$2}')"
SCRIPT

# Pipe it through SSH (avoid escaping hell)
sshpass -p 'password' ssh -o StrictHostKeyChecking=no root@REMOTE_IP 'bash -s' < /tmp/remote_collect.sh
```

**Key advantage:** No heredoc escaping issues — the script file can contain `$`, backticks, special chars safely.

**Pitfall:** If values contain parentheses like `(51%)`, `eval` will fail. Use `while IFS='=' read -r key value` parsing instead:

```bash
while IFS='=' read -r key value; do
  case "$key" in
    HOST) HOST="$value" ;;
    DISK) DISK="$value" ;;
    MEM)  MEM="$value" ;;
  esac
done <<< "$REMOTE_DATA"
```

**Alternative (SSH key pair instead of sshpass):**
```bash
ssh-keygen -t ed25519 -f ~/.ssh/remote_collect -N ""
ssh-copy-id -i ~/.ssh/remote_collect.pub root@REMOTE_IP
ssh -i ~/.ssh/remote_collect root@REMOTE_IP 'bash -s' < script.sh
```

### Pitfalls

- **Never prune Docker volumes without checking** — `ollama`, `open-webui`, and database volumes may hold valuable data
- **Never delete AI models without checking if the service is running** — LocalAI/Ollama may restart and need them
- **Flutter snap vs /opt/flutter** — check `which flutter` before deleting snap data
- **Flutter SDK on 225 vs 110 confusion** — The 225 server (this machine, privseai, 185.55.243.225) HAS Flutter projects (DADA-AI flutter_app) and needs `/root/flutter/` for `flutter build web --release`. NEVER delete `/root/flutter/` on 225 without user confirming. The 110 server (185.55.240.110) does NOT have a Flutter SDK at all. If mistakenly deleted, check `grep -A2 'sdks:' /root/DADA-AI/flutter_app/pubspec.lock` for required Flutter version, then check https://storage.googleapis.com/flutter_infra_release/releases/releases_linux.json for available versions matching the constraint. Download with `wget https://storage.googleapis.com/flutter_infra_release/releases/stable/linux/flutter_linux_<VERSION>-stable.tar.xz`, extract to `/root/flutter/`, `chown -R hermes:hermes /root/flutter`.
- **Ollama idle model burning CPU** — When `ollama runner` shows 100%+ CPU with no active connections (`ss -tlnp | grep <model_port>` shows only LISTEN, no established connections), the model is loaded but idle. Free resources with `curl -s http://localhost:11434/api/generate -d '{"model": "<model_name>", "keep_alive": 0}'`. Check loaded models with `curl http://localhost:11434/api/ps`. The model auto-expires (check `expires_at` field in `/api/ps` response) but manual unload is faster when immediate CPU recovery is needed.
- **Android SDK paths** — check `flutter config --list` for the active path
- **/tmp files** — skip files owned by running processes (check with `lsof`). Common large artifacts: `hsp-update-*` (stale update packages 2-4GB), `flutter.tar.xz` (Flutter SDK archive 1-2GB, safe if Flutter installed elsewhere), `node-compile-cache` (node build cache).
- **Git rebase in progress** — before cleaning build artifacts, check `cat .git/rebase-merge/git-rebase-todo`. Aborting rebase resets working tree, losing staged changes. Complete or abort the rebase first.
- **Multi-server cleanup** — target machine may have different services. Use SSH pipe (`ssh ... 'bash -s' < script.sh`) to collect remote data. See `references/ssh-multi-server-data.md`.
- **nginx/Caddy port 443 conflict** — If nginx fails to start (`systemctl start nginx` → exit-code 1) but `nginx -t` validates OK, check if Caddy is already on port 443: `ss -tlnp | grep ":443"`. Solution: migrate the nginx-served domain to Caddy config instead (see `web-admin-service` skill for migration pattern). Don't try to run both — Caddy and nginx cannot coexist on port 443.
- **Tailscale serve blocks Caddy on port 443** — After a server reboot, Caddy may fail with `listen tcp :443: bind: address already in use`. The culprit is often Tailscale's `serve` feature, which binds port 443 by default to proxy traffic to a local service (e.g., OpenClaw gateway on :18789). Since Tailscale starts before Caddy on boot, it wins the port race. **Diagnosis:** `tailscale serve status` shows a proxy rule on port 443. **Immediate fix:** `tailscale serve off` then `systemctl restart caddy`. **Permanent decision:** If tailnet proxy access is needed, reconfigure Tailscale serve on a non-conflicting port or set up Caddy to serve that route instead.
- **Cloudflare 525 after web server restart** — When a site proxied through Cloudflare (orange cloud) returns 525, the origin web server is down or unreachable, OR the origin presents a self-signed certificate. Check: (1) web server running? (systemctl status nginx/caddy), (2) port conflict? (ss -tlnp | grep 443), (3) firewall blocking? (ufw status), (4) **Caddy `tls internal`?** — If Caddy is configured with `tls internal`, it serves a self-signed cert that Cloudflare rejects with 525 (origin SSL handshake failure). Fix: switch to a valid Let's Encrypt certificate. If the domain already has an LE cert under `/etc/letsencrypt/live/<domain>/`, change the Caddyfile line from `tls internal` to `tls /etc/letsencrypt/live/<domain>/fullchain.pem /etc/letsencrypt/live/<domain>/privkey.pem`, then fix permissions (see next pitfall) and reload Caddy. If the domain was served by nginx but nginx is stopped due to Caddy port conflict, migrate to Caddy (see `web-admin-service` skill).
- **Cloudflare cache purge via API** — When a user reports old content despite a fresh deployment, first `systemctl reload caddy`, then purge Cloudflare cache. API usage (execute from server):

```bash
ZONE_ID=$(curl -s -X GET "https://api.cloudflare.com/client/v4/zones?name=example.com" \
  -H "X-Auth-Email: user@example.com" \
  -H "X-Auth-Key: <api_key>" | python3 -c "import sys,json; print(json.load(sys.stdin)['result'][0]['id'])")

curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/purge_cache" \
  -H "X-Auth-Email: user@example.com" \
  -H "X-Auth-Key: <api_key>" \
  -H "Content-Type: application/json" \
  -d '{"files":["https://example.com/","https://example.com/page/"]}'
```

⚠️ **Cloudflare cache purge alone won't fix Service Worker cache** — If the user's browser has an installed Service Worker from a previous visit, it will serve the old cached app regardless of Cloudflare cache state. The user must unregister the SW (F12 → Application → Service Workers → Unregister) in their browser. For Flutter Web apps, this is the most common cause of "I still see the old version" after deployment (see `flutter-web-deploy` skill's "Browser/Service-Worker Cache" section).
- **OpenClaw gateway: Telegram polling silently stuck** — The OpenClaw gateway process may appear healthy (`ss -tlnp` shows port 18789 listening, `curl /health` returns `{"ok":true,"status":"live"}`) but actually be **stuck on Telegram polling**. The bot stops consuming updates: messages pile up unsent. The telltale sign: `curl "https://api.telegram.org/bot<TOKEN>/getUpdates?offset=<LAST_KNOWN_OFFSET>"` shows pending updates (update_ids higher than the last consumed offset) that never decrease. The `update-offset-default.json` in `~/.openclaw/telegram/` contains the last processed update ID. If the offset stays the same while `getUpdates` returns new updates, the gateway's polling loop is deadlocked. **Fix:** Kill the PID (`kill -9 <PID>`), confirm port is free (`ss -tlnp | grep 18789`), then restart the PM2-managed version. The new process will poll from the stale offset, catch up, and resume consuming updates.
- **Let's Encrypt cert permission denied for Caddy** — When migrating an nginx domain to Caddy with existing Let's Encrypt certs, Caddy may fail with `open .../fullchain.pem: permission denied`. The symlink chain `/etc/letsencrypt/live/<domain>/fullchain.pem → ../../archive/<domain>/fullchain1.pem` requires traverse permission on all parent dirs. Fix:
  ```bash
  chmod 755 /etc/letsencrypt/archive/  # was 700, Caddy can't traverse
  chmod 755 /etc/letsencrypt/live/
  chmod 644 /etc/letsencrypt/archive/<domain>/fullchain1.pem
  chmod 644 /etc/letsencrypt/archive/<domain>/privkey1.pem
  ```
  Caddy runs as the `caddy` user, not root. The archive directory defaults to `700` (root-only). Without `chmod 755`, Caddy cannot `open()` the symlink target, even though the live/ symlink itself is world-readable. This is a one-time fix per domain per cert renewal cycle.
- **UFW bloat — 50+ rules accumulate silently** — Over months, every new service setup adds a UFW allow rule. None are ever removed. The result: PostgreSQL, SMTP, Syncthing, rclone, Ollama, debug ports all open to Anywhere. **Fix:** Periodically reset to minimal (SSH + HTTP + HTTPS + Tailscale) and re-add only what's needed via Caddy reverse proxy.
- **SSH password auth left enabled after key setup** — The default Ubuntu install enables both key AND password auth. Once `authorized_keys` is populated and tested, disable `PasswordAuthentication` in sshd_config. Without this, the server is a permanent brute-force target.

## Cache Directory Reference

When investigating disk space, here's a quick-reference for common cache/state directories:

| Path | Typical Size | Safe? | Notes |
|------|-------------|-------|-------|
| `~/.cache/uv/` | 2-7G | ✅ | `uv cache prune` or `rm -rf`; non-essential, rebuilds on next `uv sync`. 200+ stale archive versions common on Python-heavy dev servers, each containing torch/CUDA libs |
| `~/.cache/pip/` | 100M-1G | ✅ | `pip cache purge` |
| `Docker build cache` | 2-14G | ✅ | `docker builder prune -f` or `docker builder prune -f --all`. Separate from `docker system prune`. Check with `docker system df` |
| `~/.cache/puppeteer/` | 0.5-2G | ✅ browser binaries |
| `~/.cache/ms-playwright/` | 0.5-1G | ✅ browser binaries |
| `~/.cache/yarn/` | 0.1-1G | ✅ |
| `~/.npm/` | 0.1-4G | ✅ `npm cache clean --force` |
| `~/.local/share/pnpm/` | 2-8G | ✅ PNPM global store (package archives). `pnpm store prune` removes unreferenced packages. Safe to clear — packages re-download on next install. Check with `du -sh ~/.local/share/pnpm/`.
| `~/.cargo/registry/` | 0.2-1G | ✅ `rm -rf ~/.cargo/registry/cache` |
| `~/.pub-cache/` | 0.1-2G | ✅ (Flutter/Dart) |
| `~/.dotnet/` | 0.5-2G | ⚠️ SDK may be needed |
| `~/.gradle/` | 3-14G | 🔴 Multiple Gradle distribution versions accumulate (8.3, 8.9, 8.10.2, 8.11.1…). Keep only latest: `rm -rf ~/.gradle/caches/<old-version>`. For full reclamation (post-build): `rm -rf /root/.gradle/caches` — saves ~14G, safe if no builds are running. Gradle will re-download on next build. |
| `~/.hyperspace/` | 2-8G | ⚠️ agent venv with PyTorch + CUDA. Check `ps aux | grep hyperspace` first. `autoresearch/.venv` alone can be 6.9G; `training/.venv` another 1.1G |
| `/var/lib/containerd/` | 15-25G | ⚠️ containerd overlayfs + content store. Separate from `/var/lib/docker/`. `docker system prune` does NOT clean containerd — it's Docker's underlying runtime. To reclaim: `ctr images prune` (needs root), or remove unused snapshots via `containerd` garbage collection. On docker-only setups, this grows inline with docker usage; on multi-container-runtime servers (containerd-native services), it can exceed docker's own disk usage. |
| `~/.rustup/toolchains/` | 1-3G each | ⚠️ remove nightly if stable suffices |
| `~/.pm2/` | 1-4G | ✅ mostly logs, `pm2 flush` |
| `/opt/android-sdk/` | 4-5G | ⚠️ Android SDK + NDK |
| `/opt/flutter/` | 3-4G | ⚠️ Flutter SDK |
| `/root/flutter/` | 2-3G | ⚠️ Flutter SDK (extracted tarball, 225 서버에만 존재) — 110 서버에는 없음. **225 서버에서 삭제 시 Flutter web build 불가능** (DADA-AI flutter_app 빌드 필요). `flutter pub get` + `flutter build web --release`로 테스트. Flutter 버전 확인: `/root/flutter/bin/flutter --version` |
| `project-dir/venv` or `project-dir/.venv` | 2-7G each | ⚠️ project-local Python venvs (PyTorch + CUDA). Check `ps aux | grep <project>` before removing. Single-script projects with 5GB venvs are safe to delete; `uv sync` recreates it |
| `project-dir/node_modules` | 0.5-2G each | ⚠️ only remove if user confirms project is unused |
| `project-dir/target/` (Rust) | 0.5-5G each | ✅ Rust build artifacts. `rm -rf project-dir/target/` |

## Quick Wins (Always Safe)

```bash
# PM2 logs (often gigabytes after many restarts)
pm2 flush
truncate -s 0 ~/.pm2/pm2.log

# Package manager caches
npm cache clean --force
pip cache purge
apt-get clean

# Journal logs (keep last 3 days)
journalctl --vacuum-time=3d

# Rust build artifacts (target/ directories)
find /root -maxdepth 4 -type d -name "target" \( -path "*/rust/*" -o -path "*/rust_core/*" -o -path "*/target" \) 2>/dev/null \
  | while read d; do du -sh "$d" 2>/dev/null; rm -rf "$d"; done

# Standalone DEB/SDK archives (already installed)
# Check with `ls -lhS /root/*.deb /root/*.tar.gz /root/*.tar.xz /root/*.jar 2>/dev/null`
# Delete if the tool is already installed or the app is already extracted
```

## New Secondary Disk Setup

### Step-by-Step

```bash
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT | grep -v loop
echo -e "g\nn\n\n\n\nw" | fdisk /dev/vdb
mke2fs -t ext4 -F -E nodiscard /dev/vdb1  # -E nodiscard skips slow TRIM on 1TB+
mkdir -p /data && mount /dev/vdb1 /data
UUID=$(blkid -s UUID -o value /dev/vdb1)
echo "UUID=$UUID  /data  ext4  defaults,nofail  0  2" >> /etc/fstab
mkdir -p /data/{cache,backups,logs,docker,projects,media}
```

### Pitfalls

- **`mke2fs` says "in use by the system"** → stale GPT metadata. `wipefs -af /dev/vdb` then recreate. If persists, reboot.
- **`-E nodiscard`** — saves 5-10 min on 1TB. Skip unless secure erase needed.
- **`mkfs.ext4` blocked** → use `mke2fs -t ext4 -F` instead.
- **Direct disk format** → `mke2fs -t ext4 -F /dev/vdb` (no partition) works if kernel won't release the partition.
- **`parted` vs `fdisk`** → `parted -s /dev/vdb mklabel gpt` is more reliable for clearing stale GPT.

### S3-Compatible Storage (RustFS) on New Disk

```bash
mkdir -p /data/rustfs/{data,logs} && chown -R 10001:10001 /data/rustfs/data /data/rustfs/logs
docker run -d --name rustfs --restart unless-stopped \
  -p 9000:9000 -p 9002:9001 \
  -v /data/rustfs/data:/data -v /data/rustfs/logs:/logs \
  -e RUSTFS_ACCESS_KEY=<key> \
  -e RUSTFS_SECRET_KEY=<secret> \
  rustfs/rustfs:latest
mc alias set rustfs http://localhost:9000 <key> <secret> --api S3v4
mc mb rustfs/my-bucket && mc anonymous set download rustfs/my-bucket
mc admin user svcacct add rustfs <key> --access-key <svc-key> --secret-key <svc-secret>
```

**⚠️ Minima uses port 9001** — map RustFS console to 9002.

**Client .env (Laravel/Loops — rclone mount approach, recommended):**
```
# FILESYSTEM_DISK=local 유지 — rclone mount가 S3를 로컬 경로로 제공
# AWS 설정은 새 업로드용 s3 disk로 남겨둠 (선택사항)
AWS_ACCESS_KEY_ID=<key>
AWS_SECRET_ACCESS_KEY=<secret>
AWS_DEFAULT_REGION=us-east-1
AWS_BUCKET=<bucket>
AWS_ENDPOINT=http://<ip>:9000
AWS_USE_PATH_STYLE_ENDPOINT=true
AWS_URL=http://<ip>:9000/<bucket>
FILESYSTEM_DISK=local
```

**Client .env (Laravel/Loops — direct SDK approach):**
```
AWS_ACCESS_KEY_ID=<key>
AWS_SECRET_ACCESS_KEY=<secret>
AWS_DEFAULT_REGION=us-east-1
AWS_BUCKET=<bucket>
AWS_ENDPOINT=http://<ip>:9000
AWS_USE_PATH_STYLE_ENDPOINT=true
AWS_URL=http://<ip>:9000/<bucket>
FILESYSTEM_DISK=s3
```

### Rclone Mount (Transparent S3 Migration)

기존 로컬 스토리지를 S3로 **제로 다운타임 마이그레이션**하는 패턴. 앱은 `FILESYSTEM_DISK=local`을 계속 사용하며, rclone mount가 S3 버킷을 로컬 디렉토리로 제공한다.

```bash
# ---- 1. rclone 설치 & 설정 ----
curl -s https://rclone.org/install.sh | bash

cat >> /root/.config/rclone/rclone.conf << 'EOF'
[rustfs]
type = s3
provider = Other
access_key_id = <key>
secret_access_key = <secret>
region = us-east-1
endpoint = http://<RUSTFS_IP>:9000
EOF

# ---- 2. 기존 파일 동기화 (앱 실행 중 가능) ----
rclone sync --progress /app/storage rustfs:bucket/

# ---- 3. 마운트 전환 ----
# 앱 중지 → storage 백업 → rclone mount → 앱 재시작
docker compose stop app
mv /app/storage /app/storage.bak && mkdir -p /app/storage

rclone mount rustfs:bucket /app/storage --daemon \
  --vfs-cache-mode=writes --allow-other \
  --uid=33 --gid=33

docker compose up -d app

# ---- 4. systemd 자동 마운트 ----
cat > /etc/systemd/system/rclone-storage.service << 'SVC'
[Unit]
Description=rclone mount for S3 storage
After=network-online.target docker.service
Wants=network-online.target
[Service]
Type=forking
ExecStart=/usr/bin/rclone mount rustfs:bucket /app/storage \
  --vfs-cache-mode=writes --allow-other --uid=33 --gid=33
ExecStop=/bin/fusermount -u /app/storage
Restart=always
RestartSec=10
[Install]
WantedBy=multi-user.target
SVC

systemctl daemon-reload && systemctl enable rclone-storage.service
```

**Pitfalls:**
- Docker `restart` doesn't reload .env — use `docker compose up -d --force-recreate` instead
- Old rclone via apt (v1.53) doesn't have modern VFS caching — always install latest via rclone.org
- The service systemd unit must start **before** the app Docker container (or the mount path will be empty when the container starts)
- `Docker Compose` service names != container names — check with `docker compose ps --services`
- **For companion services (Web GUI on :5572, WebDAV on :5573),** see `linux-storage-diagnostics` skill → `references/rustfs-loops-s3-integration.md` → Appendix for full systemd service files and auth setup.

## containerd Crash Recovery (Broken Symlink / Restart Loop)

containerd silently failing to start can cascade into a full Docker crash loop. This section covers the most common hidden failure.

### Symptom

```bash
systemctl status containerd
# → Active: activating (auto-restart) (Result: exit-code)
# → Process: ... ExecStart=/usr/bin/containerd (code=exited, status=1/FAILURE)
# → restart counter is at 1065+

journalctl -u containerd --no-pager -n 5
# → containerd: mkdir /var/lib/containerd: file exists
```

Docker follows: `systemctl status docker` shows `activating (start)` indefinitely with `restart counter is at 87+`. Docker can't start because containerd is down.

### Root Cause

`/var/lib/containerd` is a **broken symbolic link** pointing to a directory that doesn't exist. containerd calls `mkdir /var/lib/containerd`, but since the symlink already exists (even though broken), the syscall returns `EEXIST`. containerd treats this as a fatal error and exits.

### Diagnostic

```bash
file /var/lib/containerd
# → /var/lib/containerd: broken symbolic link to /data/containerd

ls -la /var/lib/ | grep containerd
# → lrwxrwxrwx ... containerd -> /data/containerd

# Check if the target exists
ls -d /data/containerd 2>/dev/null || echo "TARGET MISSING"
```

### Fix

```bash
# Create the missing target directory
mkdir -p /data/containerd

# Verify the symlink now resolves
file /var/lib/containerd
# → /var/lib/containerd: symbolic link to /data/containerd

# Start containerd (systemd will auto-restart if it's in a restart loop)
systemctl start containerd

# Verify
systemctl is-active containerd
# → active

# Then Docker recovers automatically
systemctl is-active docker
# → active (may take a few seconds)
```

### Why This Happens

- `/var/lib/containerd` is often symlinked to a separate data partition (`/data/`, `/mnt/storage/`, etc.)
- If that partition fails to mount at boot (fsck delay, missing entry in `/etc/fstab`), or the directory was deleted/moved during maintenance, the symlink becomes broken
- Systemd restart loops compound the problem — each failed start increments the counter rapidly (1000+ in minutes)

### Prevention

```bash
# Verify the symlink target is on a properly mounted filesystem
grep '/data' /etc/fstab
grep '/data' /proc/mounts

# Add `nofail` to the mount options so a missing disk doesn't block boot:
# UUID=<uuid> /data ext4 defaults,nofail 0 2
```

### Related: Docker Container Loss After Restart Loop

After extended restart loops (dozens to hundreds of cycles), Docker may have **lost some or all containers**. The containers' filesystems persist in `/var/lib/docker/volumes/` but the container metadata is gone. To recover:

```bash
# 1. Identify what's running
docker ps -a

# 2. List surviving volumes
docker volume ls

# 3. Re-pull images and recreate containers with the same config
#    (check ~/.hermes/data/*.json for state info, or docker inspect of any surviving containers)
docker pull <image>
docker run -d --name <name> --restart unless-stopped \
  -p <host_port>:<container_port> \
  -v <volume_name>:<mount_path> \
  -e ENV_VAR=value \
  <image>
```

**Common casualty:** S3-compatible storage containers (MinIO, RustFS) that serve as the storage backend for other services. Their data is in a Docker volume or bind mount and survives, but the container must be recreated with the exact same credentials and config.

### RustFS Container Recovery Checklist

When a RustFS container (S3-compatible storage, often named `rustfs-container`) is lost:

1. **Data lives at the bind mount** — Check `/data/rustfs/data/` for the `.rustfs.sys/` directory and bucket data
2. **Pull the image** — `docker pull rustfs/rustfs` (~45 MB)
3. **Run with the original credentials** — RustFS does not persist access keys in its data directory; they must be passed via `-e RUSTFS_ACCESS_KEY=<key> -e RUSTFS_SECRET_KEY=<secret>`
4. **Hostname resolution** — The container's Docker hostname (`rustfs-container`) only resolves inside Docker's internal network. For rclone on the **host** to reach it:
   - Use `localhost` and ensure UFW allows the port, OR
   - Run rclone inside the container (copy binary: `docker cp $(which rclone) rustfs-container:/usr/local/bin/rclone`)
   - Configure rclone inside the container for S3 API access

### UFW + Docker Port Mapping Pitfall

When a Docker container maps a port (`-p 9000:9000`), the Docker proxy listens on `0.0.0.0:9000`. However, UFW's default DROP policy may still **block incoming connections** to that port from the host or external networks.

```bash
# Port shows as listening
ss -tlnp | grep 9000
# → LISTEN 0 0 0.0.0.0:9000 ... (docker-proxy)

# But connections hang/timeout
curl -s --connect-timeout 5 http://localhost:9000/
# → timeout

# Check UFW
ufw status | grep 9000
# → (not listed — blocked!)
```

**Fix:** Allow the port explicitly in UFW:
```bash
ufw allow 9000/tcp comment 'RustFS S3'
```

**Why this happens:** The Docker proxy binds to the host's IP, but the incoming packet still traverses `iptables` filter rules (INPUT chain) or the `ufw-before-input` chain. If there's no explicit ALLOW rule for the port, UFW's default policy (`deny (incoming)`) drops it.

**Exception:** Traffic from **other Docker containers** (via the `docker0` bridge) bypasses UFW because it enters through the FORWARD chain, not INPUT. This is why `docker exec` from inside the container or connections from other containers work, but host→localhost connections do not.

**Diagnosis pattern:** If a service works via `docker exec` but fails via `localhost:<port>` from the host, suspect UFW blocking the port mapping.

## Docker Prune Pitfall: Why It May Reclaim 0B

If ALL containers are running, every image is "in use" and nothing is pruned:
```bash
docker ps                          # Are there stopped containers?
docker images | grep "<none>"     # Any dangling images?
```
If everything is active, prune won't help — stop/remove unused containers first.

## Korean Language Response Format

When the user requests in Korean (서버 진단), format results with:
- Tables for process/disk entries
- Color-coded severity: 🔴 Critical / 🟡 High / 🟢 Normal
- Root cause analysis + suggested actions included

## Multi-Server Discovery (Name → IP Resolution)

When user refers to servers by short names ("110 서버", "225 서버", "15서버"):

**First, check the Obsidian vault** — the user's server inventory may be documented there. Look for:
- `서버 인프라 (Server Infra).md` — contains IPs, purposes, and SSH credentials
- `사용자 프로필 (User Profile).md` — may mention server counts and roles
- `메모리 (Memory).md` — may have archived multi-server architecture notes

Sample vault path: `/root/obsidian-vault/📦 서버볼트-스냅샷/02-인프라-메모리/서버 인프라 (Server Infra).md`

Only fall back to network discovery if the vault doesn't have the info:

```bash
# Check this server's own IP
hostname -I
ip route | head -5

# Check /etc/hosts
grep -i "110\|225" /etc/hosts

# Check SSH config
grep -A3 "110\|225" ~/.ssh/config 2>/dev/null

# Try direct SSH
ssh -o StrictHostKeyChecking=no -o ConnectTimeout=5 root@<IP> "hostname; df -h /"
```

**Real case:** "225 서버" was this server (185.55.243.225 discovered via `ip route`). "110 서버" was 185.55.240.110 — a different subnet. `.245` (225) and `.240` (110) subnets may not ping each other but SSH works directly.

## Recurring Cleanup via Cron Job

For automated weekly maintenance, create a no_agent cron job using the `scripts/disk-cleanup.sh` script. The active instance on this server (225) is named "Weekly Disk Cleanup" (job_id `ac7b2864025b`, schedule `0 3 * * 0`).

```bash
# 1. Ensure the script exists at ~/.hermes/scripts/disk-cleanup.sh
#    (auto-linked from this skill's scripts/ directory)

# 2. Create the cron job (adjust schedule as needed):
cronjob action=create \
  name="Weekly Disk Cleanup" \
  script=disk-cleanup.sh \
  no_agent=true \
  schedule="0 3 * * 0" \
  deliver=origin
```

The script performs these safe operations:
- `uv cache prune` (remove stale Python venv archives)
- `pip cache purge` (pip HTTP cache)
- `npm cache clean --force`
- `apt clean`
- `journalctl --vacuum-time=3d` (keep 3 days of logs)
- `docker system prune -f` (dangling containers/images only — safe for running services)
- Gradle old version auto-removal (keeps latest only)

**⚠️ Pitfall — Avoid `docker system prune -a`:** The `-a` flag removes ALL unused images, including ones that running containers might need after restart. If containers restart due to crashes/updates, they'll re-download images, consuming bandwidth and potentially filling disk again. Stick with `-f` (dangling only) for automated jobs.

## References

- `references/docker-container-recovery.md` — Reconstruct `docker run` commands from `docker inspect` metadata when containers are accidentally destroyed
- `references/cai-cybersecurity-ai.md` — CAI (Cybersecurity AI) framework installation
- `references/rclone-webgui-webdav-setup.md` — Rclone Web GUI (port 5572) and WebDAV (port 5573)
- `references/disk-cleanup-checklist.md` — Quick reference checklist for routine cleanup
- `references/cross-server-file-sync.md` — Cross-server file sync (rsync + SSH key + cron)
- `references/remote-docker-stack-healthcheck.md` — Remote Docker stack health check via SSH
- `references/infrastructure-security-hardening.md` — Full infrastructure security hardening workflow
- `references/disk-analysis-example.md` — Disk analysis session example with report format (absorbed from linux-storage-diagnostics)
- `references/rustfs-loops-s3-integration.md` — RustFS + Loops S3 storage integration
- `references/disk-analysis-commands.md` — Quick disk analysis command reference (absorbed from linux-storage-diagnostics)
- `references/new-disk-setup.md` — New disk setup (KVM hot-plug precautions) (absorbed from linux-storage-diagnostics)
- `references/umami-troubleshooting.md` — Umami analytics dashboard troubleshooting (zero-data fix, API format, DB checks, container restart)

## Related Skills

- `project-health-audit` — Project health checks
- `security-audit` — Security scanning
- `self-hosted-docker-deployment` — Docker Compose app deployment

The `linux-storage-diagnostics` skill has been absorbed here. Its key insights — UV cache behavior (`du` vs `df` discrepancy after prune), KVM hot-plug disk troubleshooting, and Clean vs Upgrade decision strategy — are now integrated into this skill's disk analysis and cleanup procedures.
