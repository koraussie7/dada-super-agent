# DADA Menu Icon Service Connection State

Last verified: 2026-06-11 (updated with 다낭정보 addition + service fixes)

## Current Menu Service Status

### 🪐 DADA (Core)

| # | Icon | Service | URL | Status | Fix Applied |
|---|------|---------|-----|--------|-------------|
| 1 | universe.svg | Universe | https://universe.privseai.com | ✅ 308 → dadatube.privseai.com ✅ | — |
| 2 | dtube.svg | DTube | https://universe.privseai.com/dtube/ | ✅ 308 → ✅ | — |
| 3 | mastodon.svg | Mastodon | https://privseai.com | ✅ 200 | — |
| 4 | dada.svg | DADA Main | https://dada.privseai.com | ✅ 200 (after fix) | PM2 bash wrapper, 0 restarts |
| 5 | hermes.svg | Hermes | https://privseai.com/dashboard | ✅ 200 (after fix) | Dashboard started on :9119, Caddy route added |
| 6 | live.svg | Live | https://live.privseai.com | ❌ 502 | OwnCast not installed |

### 📱 Social/Shorts

| # | Icon | Service | URL | Status | Fix Applied |
|---|------|---------|-----|--------|-------------|
| 7 | loops.svg | Loops | https://loops.privseai.com | ✅ 200 | — |
| 8 | peertube.svg | PeerTube | https://peertube.kbizhub.com | ❌ no response | External service down |
| 9 | tv.svg | NSPO TV | https://nspotv1.com/tv | ❌ 404 | External service changed URL |

### 🛠 Tools

| # | Icon/Emoji | Service | URL | Status | Fix Applied |
|---|-----------|---------|-----|--------|-------------|
| 10 | apps.svg | Apps | https://privseai.com/app/ | ✅ 200 | URL changed from app.privseai.com |
| 11 | 💳 (emoji) | Pay | https://pay.privseai.com | ✅ 200 | Needs SVG icon |
| 12 | 🛍 (emoji) | Shopping | https://api.privseai.com/shopping | ❌ 525 | URL cleaned (#/ removed), SSL issue persists |
| 13 | 🔗 (emoji) | 다링크 | https://jusomoa.site | ✅ 301 → jusogo.markets | External, needs SVG icon |
| 14 | 🖥 (emoji) | Puter | https://puter.muhantube.com/auto | ❌ 525 | External, needs SVG icon |
| 15 | 🤖 (emoji) | DADA Bot | https://privseai.com/app/#/auth | ✅ (behind app/) | URL changed from app.privseai.com |

### Dock

| Icon | URL | Status |
|------|-----|--------|
| mastodon | https://privseai.com | ✅ |
| universe | https://universe.privseai.com | ✅ |
| dtube | https://universe.privseai.com/dtube/ | ✅ |
| apps | https://privseai.com/app/ | ✅ (fixed) |

## Broken Services That Need Installation

| Service | URL | Backend | Required Action |
|---------|-----|---------|-----------------|
| Live (OwnCast) | live.privseai.com | OwnCast on port 8180 | Docker install from scratch |
| PeerTube | peertube.kbizhub.com | PeerTube on VPS3 port 9000 | Container not running |

## SVG Icons Still Missing (emoji fallback)

- pay.svg (💳) — green gradient `#43a047` → `#2e7d32`
- shopping.svg (🛍) — orange gradient `#ff8f00` → `#ff6f00`
- dalink.svg (🔗) — blue gradient `#0d47a1` → `#002171`
- puter.svg (🖥) — brown gradient `#6d4c41` → `#4e342e`
- bot.svg (🤖) — purple gradient `#7b1fa2` → `#4a148c`

## Commands for Service Verification

```bash
# Quick check all menu icons
grep -oP 'href: "https?://[^"]+' /var/www/privseai/menu/_shared/menu.js

# Bulk HTTP status check
for url in \
  https://universe.privseai.com \
  https://universe.privseai.com/dtube/ \
  https://privseai.com \
  https://dada.privseai.com \
  https://privseai.com/dashboard \
  https://live.privseai.com \
  https://loops.privseai.com \
  https://peertube.kbizhub.com \
  https://nspotv1.com/tv \
  https://privseai.com/app/ \
  https://pay.privseai.com \
  https://api.privseai.com/shopping \
  https://jusomoa.site \
  https://puter.muhantube.com/auto; do
  code=$(curl -sk -o /dev/null -w "%{http_code}" --max-time 5 "$url" 2>/dev/null || echo "FAIL")
  echo "$code  $url"
done
```
