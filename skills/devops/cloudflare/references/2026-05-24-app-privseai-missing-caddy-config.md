# 2026-05-24: app.privseai.com Cloudflare 525 — Missing Origin Caddy Config

## Situation
User reported "지도가 변경안돼었음" — the map on app.privseai.com wasn't updating/loading. Site returned Cloudflare 525 SSL handshake error.

## Root Cause
The domain `app.privseai.com` was:
1. ✅ Configured in Cloudflare DNS (A record proxied → orange cloud)
2. ❌ **Not configured in Caddy** (no site block in any active Caddyfile)

The Caddy config file (`/etc/caddy/Caddyfile.kbizhub`) had been renamed to `.bak` and the `import Caddyfile.kbizhub` line in the main Caddyfile was commented out.

## Architecture
- **Domain**: app.privseai.com → Cloudflare proxy (orange cloud) → origin: 185.55.243.225
- **Origin server**: Caddy v2.11.3 serving from `/root/FoodPanda-Flutter-Clone-User/build/web/`
- **Config location**: `/etc/caddy/Caddyfile.kbizhub` (was disabled as `.bak`)
- **Main Caddyfile**: `/etc/caddy/Caddyfile` imports `Caddyfile.part` and `Caddyfile.ktv` — Caddyfile.kbizhub was commented out
- **App**: FoodPanda Flutter web app with map feature (Flutter SPA routing)

## Diagnosis Steps

```bash
# 1. DNS resolves to Cloudflare
dig app.privseai.com +short
# → 188.114.97.3 (Cloudflare)

# 2. Direct access shows 525
curl -sI https://app.privseai.com/ | head -5
# → HTTP/2 525

# 3. Search for domain in Caddy configs
grep -rl "app.privseai.com" /etc/caddy/
# → /etc/caddy/Caddyfile.kbizhub.bak ONLY — not in active config!

# 4. Check main Caddyfile imports
grep "import" /etc/caddy/Caddyfile
# → import Caddyfile.part
# → # import Caddyfile.kbizhub  ← COMMENTED OUT!
# → import Caddyfile.ktv
```

## Fix Applied

```bash
# 1. Restore config file
cp /etc/caddy/Caddyfile.kbizhub.bak /etc/caddy/Caddyfile.kbizhub

# 2. Fix syntax (backup had orphaned directives outside site blocks)
# Rewrote clean version with only the app.privseai.com block

# 3. Uncomment import in main Caddyfile
sed -i 's|^#import Caddyfile.kbizhub$|import Caddyfile.kbizhub|' /etc/caddy/Caddyfile

# 4. Validate + reload
caddy validate --config /etc/caddy/Caddyfile
caddy reload --config /etc/caddy/Caddyfile

# 5. Verify
curl -sI https://app.privseai.com/ | head -5
# → HTTP/2 200 ✅
```

## Key Lessons
- A `.bak` config file is **completely invisible** to Caddy — it's as if the domain never existed
- The `import` line being commented out is easy to miss during a Caddy config review
- Cloudflare 525 doesn't always mean SSL mode mismatch — check if the origin even has the domain configured first
- When restoring from `.bak`, check for orphaned directives outside site blocks — the `import` inlines content, so any unprotected directives cause syntax errors
