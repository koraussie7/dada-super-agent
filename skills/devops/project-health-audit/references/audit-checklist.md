# Project Health Audit — Quick Reference Checklist

Run these 8 layers in order for a comprehensive project health audit.

## `[ ]` Layer 1: Version Control
```bash
git status --short
git diff --stat
git log --oneline -5
grep -rn "<<<<<<<\\|=======\\|>>>>>>>" --include="*.dart" --include="*.py" --include="*.rs" .
```

## `[ ]` Layer 2: Frontend Code
```bash
flutter pub get 2>&1 | tail -5
flutter analyze 2>&1 | tail -30
# Check error count only
flutter analyze 2>&1 | grep -c "^  error"
```

## `[ ]` Layer 3: Backend Routes
```bash
# List all registered routes
python3 -c "from app.main import app; [print(f'{r.methods} {r.path}') for r in app.routes if hasattr(r,'methods')]"

# Find frontend API calls
grep -rh "\.\(get\|post\|put\|delete\)(Uri.parse" lib/services/ --include="*.dart"

# Check server logs
pm2 logs <name> --nostream --lines 20 2>/dev/null | grep -E "404|500|error" | tail -10
```

## `[ ]` Layer 3.5: Spec vs Implementation
```bash
# Read project docs
cat README.md | grep -E "^\- \[ \]\|^\- \[x\]"   # Roadmap checklist

# Map screens vs navigation
ls lib/screens/ 2>/dev/null
grep -A5 "NavigationBar\|_screens\|routes:" lib/main.dart 2>/dev/null

# Check PM2 restart count (backend instability blocks feature work)
pm2 show <backend-name> 2>/dev/null | grep restarts
```

## `[ ]` Layer 4: Process Manager
```bash
pm2 list
```

## `[ ]` Layer 5: Web Server
```bash
systemctl status caddy --no-pager -l 2>/dev/null | head -5
curl -sI https://<domain>/ | grep -i content-security-policy
caddy validate --config /etc/caddy/Caddyfile 2>&1 | tail -3
```

## `[ ]` Layer 6: System Resources
```bash
df -h /
free -h
uptime
```

## `[ ]` Layer 7: Build Chain
```bash
cd <project> && cargo check 2>&1 | tail -3
# Binary freshness
stat <binary> 2>/dev/null | grep Modify
```

## `[ ]` Layer 8: Port Inventory
```bash
ss -tlnp
```
