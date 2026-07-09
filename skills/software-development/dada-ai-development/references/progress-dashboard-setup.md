# Progress Dashboard Setup

## Overview
A live progress dashboard at `https://privseai.com/dashboard/` that shows:
- Real-time server status (disk, RAM, load) for **both** production machines
- Git repository state (branch, uncommitted changes, last commit)
- Flutter Web deployment info (WASM size, build date, gzip size)
- **Agent Task Board** — Hermes, OpenClaw, and New Agent task progress
- Activity timeline
- Puter.com compatible (Puter.js SDK included)

## Multi-Server Data Collection

### Architecture
```
Cron (every 5 min)
  └─ dashboard-data.sh
       ├─ Local data (hostname, df -h, free -m, docker ps, git log)
       └─ SSH to 185.55.240.110 (p2p server) via sshpass
            └─ remote_collect.sh piped via 'bash -s < file'
                 ├─ df, free, uptime, load
                 ├─ docker ps (10 containers: loops-app, loops-db, etc.)
                 └─ nginx status, listening ports
       └─ Output: data.json
            └─ Served by Caddy at /dashboard/data.json
                 └─ HTML dashboard reads via fetch(), refreshes every 30s
```

### Key Files
| File | Purpose |
|------|---------|
| `/var/www/privseai/puter-apps/progress-dashboard/index.html` | Main dashboard (HTML/CSS/JS + Puter SDK) |
| `/var/www/privseai/puter-apps/progress-dashboard/app.json` | Puter.com app manifest |
| `/var/www/privseai/puter-apps/progress-dashboard/dashboard-data.sh` | Data collector (runs via cron) |
| `/var/www/privseai/puter-apps/progress-dashboard/remote_collect.sh` | Remote server data script (piped via SSH) |
| `/var/www/privseai/puter-apps/progress-dashboard/data.json` | Generated JSON data |
| `/var/www/privseai/puter-apps/progress-dashboard/PLAN.md` | Multi-agent collaboration plan |

### Caddy Route
```caddy
handle_path /dashboard/* {
    root * /var/www/privseai/puter-apps/progress-dashboard
    file_server
}
```

### Access Points
| Resource | URL |
|----------|-----|
| Dashboard | `https://privseai.com/dashboard/` |
| Data API | `https://privseai.com/dashboard/data.json` |
| Puter Manifest | `https://privseai.com/dashboard/app.json` |

### Agent Task Board (Embedded in Dashboard)
Three agents with task lists and progress percentages:

| Agent | Icon | Focus | Init Progress |
|-------|------|-------|---------------|
| 🔵 Hermes | `#6366f1` | Git rebase, deploy, Flutter build | 45% |
| 🟠 OpenClaw | `#f97316` | Rust core, P2P, FastAPI | 30% |
| 🟢 New Agent | `#22c55e` | Flutter UI, screens, components | 15% |

Each agent has individual tasks with status: `pending` (⬜), `in_progress` (🔄), `done` (✅). Progress bar and percentage are auto-calculated.

### Server Topology

| Machine | Hostname | IP | Key Services |
|---------|----------|----|--------------|
| **privseai** | privseai | 185.55.243.225 | Caddy, OpenClaw Gateway, Flutter web, Syncthing |
| **p2p** | p2p | 185.55.240.110 | Nginx, Docker (10 containers: loops, 3pl, kstarterpack), MariaDB |

## Multi-Agent Collaboration Plan

See `PLAN.md` in the dashboard directory. The plan divides work into 4 workstreams:

1. **Git Rebase & Codebase Stabilization** — Hermes Agent
2. **Flutter UI Completion** — New Agent
3. **Rust Core + FastAPI Server** — OpenClaw
4. **Integration & Deployment** — All agents

### Git Rebase State (as of 2026-05-14)

The `/root/DADA-AI/` repo has a **stuck interactive rebase**:
- Rebase onto `081cc64` (README.md update)
- 1 commit applied (`da51b36` — clean architecture refactoring), **67 files staged**
- **README.md conflict** (both sides added)
- 6 remaining commits to pick (Fix web errors, web-compatible image picker, switch to Ollama, etc.)
- 34 unstaged files with additional modifications
- After rebase, these should be committed as a single cleanup commit
