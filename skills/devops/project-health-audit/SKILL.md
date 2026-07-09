---
name: project-health-audit
description: "Comprehensive project health audit — systematically check all project components (git, frontend, backend, infrastructure, build chain) to identify issues before they become production incidents."
version: 1.0.0
metadata:
  hermes:
    tags: [health-check, audit, diagnostics, multi-service, code-review, infrastructure]
    related_skills: [server-maintenance, systematic-debugging, dada-ai-development]
---

# Project Health Audit

## Overview

A systematic methodology for auditing the complete health of a multi-service project. Unlike `server-maintenance` (infrastructure-level checks) or `systematic-debugging` (focused root-cause analysis of a specific bug), this skill covers the full stack: code quality, API compatibility, build chain, deployment, and infrastructure.

Use this when the user says "프로젝트 문제점 파악해조" / "project health check" / "check project status" / "audit the project" — a broad diagnostic sweep across all components.

## When to Use

- User asks for a comprehensive project health check
- Before deploying to production after major changes
- Periodic maintenance audits (weekly/monthly)
- Onboarding to a new or unfamiliar project
- After merge conflicts or multi-agent collaboration sessions
- When unexplained issues appear in production

## Audit Sequence

Run these checks **in order**. Each builds on the previous. Stop and investigate red flags before proceeding to the next layer.

---

### Layer 1: Version Control Health

**Purpose:** Catch uncommitted work, merge conflicts, and divergence from remote before anything else.

```bash
# Branch & divergence
git branch -a
git log --oneline -5
echo "LOCAL AHEAD: $(git log --oneline origin/main..HEAD 2>/dev/null | wc -l)"
echo "REMOTE AHEAD: $(git log --oneline HEAD..origin/main 2>/dev/null | wc -l)"

# Uncommitted changes
git status --short
git diff --stat

# Conflict markers (silent merge poison)
grep -rn "<<<<<<<\\|=======\\|>>>>>>>" --include="*.dart" --include="*.py" --include="*.rs" --include="*.md" --include="*.yaml" --include="*.toml" --include="*.json" .
```

**Red flags:**
- Unpushed commits + remote divergence simultaneously → merge needed
- Conflict markers → broken merge, must resolve
- Uncommitted `.pyc` / `__pycache__` / build artifacts in git status → missing `.gitignore` entries

---

### Layer 2: Frontend / App Code Health

**Purpose:** Find compilation errors, deprecated APIs, missing dependencies, and code quality issues before they break the build.

#### Flutter / Dart

```bash
# Dependency health
flutter pub get 2>&1 | tail -5

# Full analysis
flutter analyze 2>&1 | tail -30

# Critical: count errors vs warnings vs info
flutter analyze 2>&1 | grep -c "^  error"
flutter analyze 2>&1 | grep -c "warning"
flutter analyze 2>&1 | grep -c "info"

# Dependency audit
flutter pub deps 2>&1 | head -30

# Check for missing deps (code imports packages not in pubspec.yaml)
# Analysis errors like "Target of URI doesn't exist" = missing dependency
```

**Red flags:**
- Any `error` in flutter analyze → build will fail
- `withOpacity()` deprecated → must migrate to `withValues(alpha: ...)` in Flutter 3.41+
- Missing dependencies (flutter_bloc, equatable, etc.) → add to pubspec.yaml
- Unused imports → remove to reduce bundle size
- `use_build_context_synchronously` → potential async context issues

```bash
# Try build (optional — may take long)
flutter build web --release 2>&1 | grep -E "^  error|Error:" | head -20
```

#### TypeScript / React / Node (if applicable)

```bash
# Lint
npx tsc --noEmit 2>&1 | tail -20
npm run lint 2>&1 | tail -20

# Dependency audit
npm audit 2>&1 | tail -10
```

---

### Layer 3: Backend / API Health

**Purpose:** Verify the backend is serving correct routes, check for missing endpoints the frontend depends on, and review response quality.

#### Route Discovery

```bash
# FastAPI (auto-generated OpenAPI)
python3 -c "
from app.main import app  # adjust import path
routes = [(r.path, r.methods) for r in app.routes if hasattr(r, 'methods')]
for path, methods in sorted(routes):
    print(f'{methods} {path}')
" 2>/dev/null

# Or via curl (if running)
curl -s http://localhost:8000/openapi.json 2>/dev/null | python3 -c "
import sys, json
d = json.load(sys.stdin)
for path, methods in sorted(d.get('paths', {}).items()):
    print(f'{list(methods.keys())} {path}')
"
```

#### Frontend-Backend Route Gap Analysis

Scan frontend service files for API call URLs, then cross-reference against actual backend routes:

```bash
# Extract all API URLs from frontend services
grep -roh 'https\?://[^/]*\(/[^\"'\"'\"' ]*\)' lib/services/ --include="*.dart" 2>/dev/null | sort -u

# Extract relative API paths
grep -roh "'/[a-z/_-]*" lib/services/ --include="*.dart" 2>/dev/null | sort -u

# Extract all HTTP method + path combinations
grep -rh "\.\(get\|post\|put\|delete\)(Uri.parse" lib/services/ --include="*.dart" 2>/dev/null
```

**Analysis:** For each relative path the frontend calls, check if the backend has a matching route. Missing routes produce 404s in production.

#### Server Logs Check

```bash
# PM2 logs (most recent errors)
pm2 logs <backend-name> --nostream --lines 30 2>/dev/null | grep -E "404|500|error|Error|traceback" | tail -10

# or journalctl
journalctl -u <service> --no-pager -n 20 2>/dev/null | grep -i error | tail -10
```

**Red flags:**
- Repeated 404s on endpoints the frontend calls → route gap
- 500 errors → server-side bugs
- 404s on `/leaderboard/*`, `/loops/*`, `/commerce/*` → feature entirely missing from backend

---

### Layer 3.5: Spec vs Implementation Gap Analysis

**Purpose:** Cross-reference project documentation (README, DESIGN_SYSTEM, roadmap, docs/) against actual deployed code to find features that are spec'd/designed but not yet implemented or accessible.

⚠️ Do this AFTER Layer 3 (backend routes are verified working) but BEFORE Layer 4 (process health). Fixing missing features is wasted effort if the backend doesn't respond.

#### Step 1: Collect the Spec

Read all project-level documentation files that define what features should exist:

```bash
# Look for project docs
find . -maxdepth 3 -name "*.md" -type f | sort
```

Key files to read:
- **`README.md`** — Key Features list, Roadmap checklist
- **`DESIGN_SYSTEM.md`** / **`DESIGN.md`** — UI components, screens, states
- **`PLAN.md`** — Project plan, feature backlog
- **`docs/`** directory — Architecture, tokenomics, migration plans
- **`SKILL.md`** (if applicable) — Project development skill that lists all screens/services

#### Step 2: Map What Exists in Code

```bash
# Discover all screens
ls lib/screens/ 2>/dev/null

# Discover all services
ls lib/services/ 2>/dev/null

# Discover all widgets
ls lib/widgets/ 2>/dev/null

# Find the app routing / bottom nav (how users reach these screens)
cat lib/main.dart | grep -A5 "NavigationBar\|_screens\|routes\|home:"
```

#### Step 3: Map What's Actually Accessible in the Deployed App

For **Flutter Web** (CanvasKit renderer):
- Use `browser_vision` for visual screenshots (DOM inspection won't show canvas-rendered elements)
- Click through all bottom nav tabs and document what appears
- Check for routes/hash navigation

For **static sites / SPAs**:
- Manually visit key URLs
- Check for 404s or placeholder content

#### Step 4: Cross-Reference

For each feature/item in the spec:

```
1. ✅ Implemented & accessible — code exists AND user can reach it
2. ✅ Code exists, NOT in nav — screen/widget exists but no access path
3. ❌ Not implemented — spec says yes, code says no
4. ❌ Roadmap — explicitly marked as future work
```

**Checklist pattern:**

```markdown
From README Key Features:
- [✅] Multi-Agent AI — backend routes exist, but no Agent Bubble UI in chat
- [✅/❌] P2P Messaging — service layer exists, Rust core not compiled/connected
- [❌] Snap & Sell — spec'd, no code
- [✅ Code exists] Commerce — LiveCommerceScreen exists but NOT in bottom nav

From DESIGN_SYSTEM.md:
- [❌] Agent UI (Hermes/OpenMythos bubbles) — not implemented
- [❌] Voice Waveform component — not implemented
- [✅] Glass Card — implemented in theme

From Roadmap:
- [❌] Location-based P2P
- [❌] Voice/video calls
```

#### Step 5: Classify & Prioritize

| Priority | Signal | Action |
|----------|--------|--------|
| 🟡 High | Code exists but not in nav | Add to navigation or create access path |
| 🟡 High | Feature partially implemented | Wire up existing code, fix integration gaps |
| 🟠 Medium | Spec'd but not started | Implement per design doc |
| 🔴 Low | Roadmap / future | Document, deprioritize |

#### Step 6: Document as Gap Plan

Write the findings to a structured markdown plan:

```markdown
# Spec vs Implementation Gap Analysis

## Phase 0 — Stability (blockers first)
- PM2 1356 restarts in 2h → fix crash loop before adding features

## Phase 1 — Low-hanging fruit (code exists, not accessible)
- [ ] Add Commerce tab to bottom nav
- [ ] Add Wallet access from Settings
- [ ] Make HomeScreen the first tab

## Phase 2 — Spec'd but unimplemented
- [ ] Agent Bubble UI components
- [ ] Voice AI / TTS integration in chat

## Phase 3 — Roadmap
- [ ] P2P Messaging (Rust Core)
- [ ] Voice/video calls
```

#### Red Flags

- 🔴 **Spec exists but ZERO code matches** — the entire feature class is missing. Ask: was this spec from a different project version?
- 🟡 **All code exists but nothing is in navigation** — common issue after rapid development. Each screen file should have a clear access path.
- 🟡 **Deployed app differs from main.dart navigation** — the deployed build may be stale or from a different branch.
- 🟡 **PM2 restart count > 100 in 24h** — the backend crashes constantly; fix this before adding more features (see Layer 4).
- ⚠️ **Flutter Web CanvasKit renders on `<canvas>`** — you can't inspect elements via DOM. Always use `browser_vision` for visual verification and check `main.dart` for the actual routing setup.

---

### Layer 4: Process & Service Manager Health

**Purpose:** Check that all services are running, stable, and not crash-looping.

```bash
# PM2 overview
pm2 list

# For each service, check restart count
pm2 show <name> 2>/dev/null | grep -E "status|restarts|uptime|unstable"

# Service logs (error channel)
pm2 logs <name> --nostream --lines 20 2>/dev/null | tail -10
```

**Red flags:**
- `restarts` > 10 in < 24h → service crash-looping
- `unstable restarts` > 0 → PM2 is rate-limiting restarts
- Service shows "online" but port is not listening → ghost process or PM2 vs systemd conflict (see `server-maintenance` skill)
- Error logs show `EADDRINUSE` → port conflict between services

---

### Layer 5: Web Server / Proxy Health

**Purpose:** Verify the web server (Caddy, nginx) is serving content correctly and the CSP/security headers are valid.

```bash
# Service status
systemctl status caddy 2>/dev/null | head -5
# or
systemctl status nginx 2>/dev/null | head -5

# Check main page
curl -s -o /dev/null -w "HTTP %{http_code}\n" http://localhost:80/

# Check Content-Security-Policy (common pain point for Flutter Web)
curl -sI https://<domain>/ | grep -i content-security-policy

# Validate Caddy config
caddy validate --config /etc/caddy/Caddyfile 2>&1

# Caddy last 10 errors from journal
journalctl -u caddy --no-pager -n 20 2>/dev/null | grep -i "error\|panic\|failed" | tail -5
```

**CSP checklist for Flutter Web:**
- `default-src 'self'` must be present
- `media-src 'self'` must be explicit (not relying on default-src)
- `script-src` needs `'unsafe-inline' 'unsafe-eval'` and `https://www.gstatic.com`
- `worker-src 'self' blob:` is needed
- `connect-src` must include the API domain and `https://www.gstatic.com`, `https://fonts.gstatic.com`
- Check for broken CSP syntax (e.g., `worker-src` without proper whitespace before it)

---

### Layer 6: System Resources

**Purpose:** Check disk, memory, and CPU headroom.

```bash
df -h /
free -h
uptime
```

**Red flags:**
- Disk > 80% → start cleanup (see `server-maintenance` skill)
- Available memory near zero + swap usage → OOM risk
- Load average > number of CPU cores → overload

---

### Layer 7: Build Chain & Binary Health

**Purpose:** Verify that compiled artifacts (Rust, Go, etc.) are up to date and the toolchain works.

```bash
# Rust
cd <project> && cargo check 2>&1 | tail -5

# Binary freshness
stat <binary-path> 2>/dev/null | grep Modify

# Check if binary is actually running (if it should be)
pgrep -f <binary-name>
```

**Red flags:**
- `cargo check` warnings for `unused` items → dead code
- Binary stale (days/weeks old) while source has recent changes
- Multiple binaries/build artifacts not running but consuming disk

---

### Layer 8: Port & Service Inventory

**Purpose:** Get a complete picture of what's listening on the server.

```bash
ss -tlnp
```

Cross-reference against expected ports for this project. Unexpected listeners may indicate forgotten services or conflicts.

---

## Report Format

After completing all layers, present findings in this format:

### 🟢 Healthy — no action needed
- Layer 1: Git clean, no conflicts
- Layer 6: Disk 78%, 26G free

### 🟡 Warning — monitor or fix when convenient
- Layer 4: openclaw-gateway 112 restarts (config issue, now stable)
- Layer 7: Rust 10 warnings (unused methods)

### 🔴 Critical — must fix
- Layer 2: Flutter analyzer errors (missing `flutter_bloc`/`equatable` deps, `withOpacity` deprecations)
- Layer 3: Backend missing `/loops/*` and `/leaderboard/*` endpoints → 404s in production
- Layer 5: CSP `worker-src` has parsing issue

### 🔥 Priority action list
| Priority | Issue | Fix | Layer |
|----------|-------|-----|-------|
| 1 | Flutter build broken | Add `flutter_bloc`/`equatable` to pubspec.yaml, migrate `withOpacity` → `withValues()` | 2 |
| 2 | 404 on Loops/Leaderboard | Implement missing backend routers | 3 |
| 3 | CSP parse error | Fix whitespace before `worker-src` | 5 |

---

## Security — Secret & Misconfig Scan

**Purpose:** Find exposed API keys, hardcoded passwords, wide-open CORS, and missing authentication before they cause a breach.

Run this standalone or as a parallel dimension alongside the 8-layer audit above.

### Step S1 — Locate All Env Files

```bash
find /root -maxdepth 4 -name '.env*' -not -path '*/venv/*' -not -path '*/.git/*' -not -path '*/node_modules/*' 2>/dev/null
```

**Red flag:** 3+ `.env*` files in the same project tree → contradictory configs likely.

### Step S2 — Exposed API Keys in Source

```bash
# OpenAI-style keys (sk-...)
grep -rn "sk-[a-zA-Z0-9]\{20,\}" --include="*.py" --include="*.env*" --include="*.dart" --include="*.{json,yaml,yml,toml}" /root/PROJECT 2>/dev/null | grep -v venv | grep -v node_modules | grep -v '.git/' | head -20

# Google Gemini keys (AIzaSy...)
grep -rn "AIzaSy[A-Za-z0-9_-]\{30,\}" --include="*.py" --include="*.env*" --include="*.dart" /root/PROJECT 2>/dev/null | grep -v venv | grep -v '.git/' | head -20

# Hardcoded fallback keys in source code (worst offender)
grep -rnE "(api_key|secret|password|token).{0,5}=.{0,5}['\"][A-Za-z0-9_/\-]{16,}" --include="*.py" /root/PROJECT 2>/dev/null | grep -v venv | grep -v '.git/' | head -20
```

**🔴 Critical:** Any hit in `.py` / `.dart` files (not `.env`) means keys are committed in git history.

### Step S3 — Hardcoded Passwords in Source

```bash
grep -rnE "(SSH_PASS|PASSWORD|DB_PASS|VAULT_PASSWORD)\s*=" --include="*.py" /root/PROJECT 2>/dev/null | grep -v venv | grep -v '.git/'
grep -rn "password.*=.*['\"][A-Za-z0-9]" --include="*.py" /root/PROJECT 2>/dev/null | grep -v venv | grep -v '.git/' | grep -v "os.getenv\|config(" | head -20
```

**🔴 Critical:** SSH passwords and database passwords in source code are game-over findings.

### Step S4 — CORS Exposure

```bash
grep -rn "allow_origins\s*=.*\[\*\]" --include="*.py" /root/PROJECT 2>/dev/null | grep -v venv | grep -v '.git/'
```

`allow_origins=["*"]` with `allow_credentials=True` means any website can make authenticated requests to your API.

### Step S5 — Auth-Free Admin/Payment Endpoints

Quick check for ingress endpoints without security decorators:

```bash
grep -B5 "@router\." /root/PROJECT/server/app/routers/admin_point.py 2>/dev/null | grep -v "depends\|auth\|token\|jwt\|api_key"
```

If an admin endpoint has no dependency injection for auth, anyone can call it.

---

## PM2 Forensics — Crash-loop & Log Analysis

**Purpose:** Diagnose why a service has high restart counts and whether the error log indicates a systemic failure vs transient noise.

### Crash-loop Detection

```bash
# For each PM2 process, gather key metrics
pm2 show <id> | grep -E 'status|restarts|uptime|unstable restarts'
```

### Error Pattern Frequency

```bash
ERROR_LOG="/root/.pm2/logs/<process>-error.log"
OUT_LOG="/root/.pm2/logs/<process>-out.log"

# Count total tracebacks
grep -c "Traceback\|Error" "$ERROR_LOG" 2>/dev/null

# Count specific error types
grep -c "Address already in use\|EADDRINUSE" "$ERROR_LOG" 2>/dev/null
grep -c "ModuleNotFoundError" "$ERROR_LOG" 2>/dev/null
grep -c "CancelledError" "$ERROR_LOG" 2>/dev/null

# Count "Invalid HTTP request" (bot traffic indicator)
grep -c "Invalid HTTP request" "$OUT_LOG" 2>/dev/null

# Log bloat check
du -sh /root/.pm2/logs/
wc -l "$ERROR_LOG" "$OUT_LOG" 2>/dev/null
```

**Key signals and root causes:**

| Pattern | Count Threshold | Likely Root Cause |
|---------|----------------|--------------------|
| `Address already in use` | > 100 | Port conflict — old process holds port, new one can't bind |
| `ModuleNotFoundError: 'dotenv'` | > 10 | Startup dependency not installed |
| `Invalid HTTP request received` | > 100 | Bots probing server; consider rate limiting or WAF |
| `CancelledError` | > 100 | asyncio task cancellation during restart |
| `WARNING: ...not set - ...will fail` | > 10 | Required env var missing |

### Log Rotation Check

```bash
ls /etc/logrotate.d/pm2* 2>/dev/null || echo "⚠️ No logrotate for PM2"
```

---

## Config & Env Coherence Audit

**Purpose:** Catch contradictory or stale configuration files that cause subtle runtime bugs.

### Step C1 — Inventory All Configs

```bash
find /root/PROJECT -maxdepth 3 \( -name '.env*' -o -name '*.yaml' -o -name 'docker-compose.yml' -o -name 'Dockerfile' \) -not -path '*/venv/*' -not -path '*/.git/*' | sort
```

### Step C2 — Check for Contradictions

```bash
# Compare env var values across env files
for f in $(find . -maxdepth 2 -name '.env*' ! -name '*.example'); do
  echo "=== $f ==="; grep -v '^#' "$f" | grep -v '^$'
done

# Check for env var name typos (e.g., OPENDCODE vs OPENCODE)
grep -rn "OPENDCODE\|OPENEODE\|OPECDODE" --include="*.py" --include="*.env*" . | grep -v venv | grep -v '.git/'
```

### Step C3 — Caddyfile Drift

```bash
diff <(grep -E 'reverse_proxy|handle |handle_path|root' /etc/caddy/Caddyfile 2>/dev/null | sort) \
     <(grep -E 'reverse_proxy|handle |handle_path|root' /root/PROJECT/Caddyfile 2>/dev/null | sort)
```

### Step C4 — Runtime Config Warnings

```bash
grep -i "not set\|missing\|failed\|deprecated\|warn.*config" /root/.pm2/logs/*-error.log 2>/dev/null | sort -u
```

---

## Quick Code Smell Profile

Run these metrics for a rapid (30-second) code quality baseline:

```bash
# Schema sprawl — same CREATE TABLE in multiple files
echo "=== Schema sprawl ==="
for t in leaderboard transactions users point_charges; do
  matches=$(grep -rn "CREATE TABLE.*$t" --include="*.py" . 2>/dev/null | grep -v venv | grep -v '.git/' | wc -l)
  [ "$matches" -gt 1 ] && echo "⚠️  $t defined in $matches files"
done

# Bare except pass — error swallowing
swallow=$(grep -rn "except.*:\s*pass\b" --include="*.py" . 2>/dev/null | grep -v venv | grep -v '.git/' | wc -l)
echo "⚠️  $swallow bare except:pass instances"

# F-string SQL injection risk
sqli=$(grep -rn 'execute.*f"' --include="*.py" . 2>/dev/null | grep -v venv | grep -v '.git/' | wc -l)
echo "⚠️  $sqli f-string SQL executes"

# Venv size indicator
du -sh server/venv/ 2>/dev/null
```

---

## Pitfalls

- ❌ **Don't skip Layer 2 (frontend)** on the assumption that the deployed build is correct — the deployed JS may be stale while the source has regressions
- ❌ **Don't assume `/health` 200 means everything works** — data-producing endpoints may fail while health endpoints succeed. Always test the actual content-producing endpoints.
- ❌ **Don't stop at one red flag** — complete all 8 layers to get the full picture before proposing fixes
- ✅ **Always verify Layer 3 (backend routes) against Layer 2 (frontend API calls)** — the most common silent failure is frontend calling nonexistent endpoints
- ⚠️ **PM2 "online" doesn't mean healthy** — a service can show "online" with 112 restarts (the PM2 process is alive but its child keeps crashing)
- ⚠️ **Caddy config validation passes but CSP still breaks** — CSP syntax errors (missing spaces between directives) don't cause config validation to fail; the browser silently ignores the broken directive
- ⚠️ **Analyzer info/warning counts matter** — 160+ `withOpacity` deprecation warnings mean the next Flutter SDK upgrade will break the build. Treat deprecation counts as technical debt.

## Related Skills

- `server-maintenance` — Infrastructure-level health checks, disk cleanup, port conflict resolution
- `systematic-debugging` — Root cause analysis of specific bugs (use after health audit identifies a bug)
- `dada-ai-development` — Full-stack DADA-AI project development specifics
