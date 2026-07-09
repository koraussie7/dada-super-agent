# Python/FastAPI Application Security Audit

Manual systematic audit methodology for running Python/FastAPI production applications. Complements automated scanning with mythos-agent.

## When to Use

- User says "보안 점검" or "전체 점검" or "문제점 파악해조"
- After deploying a new FastAPI/Python web app to production
- When investigating unexplained crashes or port conflicts

## Phase 1 — Reconnaissance

```bash
# PM2-managed processes
pm2 list

# All listening ports
ss -tlnp

# Reverse proxy config
cat /etc/caddy/Caddyfile

# Server health
df -h / && free -h && pm2 show <app-id> | grep -E 'restarts|uptime'
```

## Phase 2 — Vulnerability Scan

### 2a. Surface-level secrets scan
```bash
# Hardcoded API keys
grep -rn 'os.getenv.*, "[a-zA-Z0-9_-]\{20,\}' /path --include="*.py"

# Hardcoded passwords  
grep -rn 'PASS.*=\s*'\''.*'\' /path --include="*.py" | grep -v "os.getenv\|\.env"
```

### 2b. Authentication gaps
```bash
# Routes without auth dependencies
grep -rn "@router\." /path/routers/ --include="*.py" | grep -v "Depends\|Security"
```

### 2c. CORS misconfiguration
```python
# Check CORS settings in main.py
grep -A5 "CORSMiddleware" /path/main.py
# 🔴 allow_origins=["*"] + allow_credentials=True = dangerous
```

### 2d. SQL injection surface
```bash
grep -rn 'execute(f\|\.format(.*SELECT\|\.format(.*INSERT' /path --include="*.py"
```

### 2e. Environment variable typos
```bash
cat .env | cut -d= -f1 | sort > /tmp/env.txt
grep -rn 'os.getenv("' /path --include="*.py" | grep -oP 'os\.getenv\("([^"]+)"\)' | sort -u > /tmp/code.txt
diff /tmp/env.txt /tmp/code.txt
```

### 2f. Log bloat
```bash
ls -lh /root/.pm2/logs/*.log 2>/dev/null
```

## Phase 3 — Prioritized Remediation

### Level 1: 🔴 Critical
- Move hardcoded API keys to .env
- Fix port conflicts in start.sh

### Level 2: 🟠 High  
- Restrict CORS to specific domains
- Add auth to admin/payment endpoints
- Set up PM2 log rotation

### Level 3: 🟡 Medium
- Add missing `__init__.py` files
- Fix SQL injection via parameterized queries
- Replace bare `except: pass`

## Verification

```bash
curl -s http://localhost:PORT/health
pm2 list
pm2 show <app-id>
```

## Pitfalls
- Don't fix before cataloging
- Port conflicts often mask as other errors
- `.env` loading order matters — verify path
- PM2 `--update-env` required after .env changes
