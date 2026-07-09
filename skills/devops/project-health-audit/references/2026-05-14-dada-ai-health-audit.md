# DADA-AI Health Audit — 2026-05-14

## Context

Full-stack project check requested by Danang: "다다앱 문제점 파악해조" (find issues with the Dada app).

## Project Location

`/root/DADA-AI/` — Python FastAPI + Flutter + Rust libp2p, PM2-managed at `/root/DADA-AI/server/`

## Audit Commands Used

### Server health
```bash
df -h /                     # 232G total, 141G used (61%)
free -h                     # 15G total, 5.2G used
ss -tlnp | grep -E '8000|8080|8766'
```

### PM2 analysis
```bash
pm2 list
pm2 show 3
grep -c "Address already in use" /root/DADA-AI/server/server.log  # 856
grep -c "ERROR" /root/DADA-AI/server/server.log                  # 426
grep -c "ModuleNotFoundError:.*dotenv" /root/.pm2/logs/dada-ai-server-error.log  # 68
```

### Config audit
```bash
find . -maxdepth 2 -name '.env*' -type f
cat /root/DADA-AI/server/.env
cat /root/DADA-AI/.env.local
cat /etc/caddy/Caddyfile
cat /etc/caddy/Caddyfile.part
```

### Code smell
```bash
grep -rn "CREATE TABLE" --include="*.py" . | grep -v venv | grep -v __pycache__
  # leaderboard defined in 3 files, transactions in 2, point_charges in 2
grep -rn "allow_origins.*\[\*\]" --include="*.py" . | grep -v venv
  # main.py:allow_origins=["*"]
grep -rn "except.*pass" --include="*.py" server/ | grep -v venv | wc -l
  # 37 instances
```

## Key Findings

| Dimension | Finding | Severity |
|-----------|---------|----------|
| Security | API keys (OpenCode, Gemini, Google Maps) plaintext in `.env` | 🔴 CRITICAL |
| Security | SSH password hardcoded in `platform_routes.py:84` | 🔴 CRITICAL |
| Security | DB password hardcoded in `loops_feed_api.py:13` | 🔴 CRITICAL |
| Security | Hardcoded fallback API key in `ai_chat.py:10` | 🔴 CRITICAL |
| Stability | `EADDRINUSE` on port 8000 — 3,331 times in PM2 error log | 🔴 CRITICAL |
| Stability | PM2 42 restarts in 38h (crash loop) | 🔴 CRITICAL |
| Security | CORS `allow_origins=["*"]` with credentials | 🟠 HIGH |
| Security | Admin/point endpoints no auth | 🟠 HIGH |
| Monitoring | PM2 error log 3.1MB, no logrotate | 🟠 HIGH |
| Config | `OPENDCODE_API_KEY` typo vs `OPENCODE_API_KEY` — key silently ignored | 🟠 HIGH |
| Config | `.env.local` sets LOCALAI_URL to port 8080 (Apache2, not LocalAI) | 🟠 HIGH |
| Config | Project Caddyfile routes /api/* to port 8080, not 8000 | 🟠 HIGH |
| Config | `CEREBRAS_API_KEY` not set (3,374 warnings) | 🟠 HIGH |
| Code Quality | DB schema duplicated across 5 files | 🟡 MEDIUM |
| Code Quality | 37 bare `except: pass` swallowing errors | 🟡 MEDIUM |
| Code Quality | Taxi/Massage reuse food_connections WebSocket pool | 🟡 MEDIUM |
| Code Quality | Docker-compose.yml references deprecated server.py | 🟡 MEDIUM |
| Infra | Missing `__init__.py` in app and routers directories | 🟡 MEDIUM |
| Infra | venv 446MB with unused packages | 🟡 MEDIUM |

## Methodology

Used `delegate_task` with a comprehensive goal covering 6 dimensions: Security, Stability, Code Quality, Configuration, Monitoring, Infrastructure. Subagent read all 17 router files, all config files, PM2 logs, and produced a structured report.

## Relevant Skills

- `project-health-audit` — General methodology (now expanded with Security, PM2 Forensics, Config Audit, and Code Smell Profile sections)
- `dada-ai-development` — Project-specific development skill
