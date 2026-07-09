# Menu Icon → Service Connection Checklist

> Session-specific reference captured 2026-06-11.
> Used when user asks "메뉴아이콘에 서비스연결" or "아이콘 링크 수정".

## Current Service URL Mapping (as of 2026-06-11)

### 🪐 DADA (Core)
| Icon | URL | Status | Backend |
|------|-----|--------|---------|
| Universe | https://universe.privseai.com | ✅ 308→200 | Caddy→dadatube.privseai.com |
| DTube | https://universe.privseai.com/dtube/ | ✅ 308 | Dadatube subpath |
| Mastodon | https://privseai.com | ✅ 200 | Docker (port 3000) |
| DADA Main | https://dada.privseai.com | ✅ 200 | PM2 → uvicorn (port 8000) |
| Hermes | https://privseai.com/dashboard | ✅ 200 | `hermes dashboard --host 0.0.0.0 --insecure` (port 9119) |
| Live | https://live.privseai.com | ❌ 502 | OwnCast not installed |

### 📱 소셜 (Social)
| Icon | URL | Status | Backend |
|------|-----|--------|---------|
| Loops | https://loops.privseai.com | ✅ 200 | Docker (port 225) |
| PeerTube | https://peertube.kbizhub.com | ❌ 502 | External, not running |
| NSPO TV | https://nspotv1.com/tv | ❌ 404 | External site down/removed |

### 🛠 도구 (Tools)
| Icon | URL | Status | Backend |
|------|-----|--------|---------|
| Apps | https://privseai.com/app/ | ✅ 200 | Flutter Web at /var/www/privseai/build/web/ |
| Pay | https://pay.privseai.com | ✅ 200 | Static files at /var/www/pay/ |
| 다낭정보 | https://privseai.com/danang/ | ✅ 200 | FastAPI Python (port 8771) |
| 다낭정보 | https://privseai.com/danang/ | ✅ 200 | FastAPI Python (port 8771) |
| Shopping | https://api.privseai.com/shopping | ❌ 525 | API server SSL issue |
| 다링크 | https://jusomoa.site | ✅ 301→200 | External (jusogo.markets) |
| Puter | https://puter.muhantube.com/auto | ❌ 525 | External SSL issue |
| DADA Bot | https://privseai.com/app/#/auth | ✅ 200 | Flutter Web app hash route |

### Dock
| Icon | URL | Status |
|------|-----|--------|
| Mastodon | https://privseai.com | ✅ 200 |
| Universe | https://universe.privseai.com | ✅ 308 |
| DTube | https://universe.privseai.com/dtube/ | ✅ 308 |
| Apps | https://privseai.com/app/ | ✅ 200 |

## Quick Verify Command
```bash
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
  https://privseai.com/danang/ \
  https://privseai.com/danang/ \
  https://api.privseai.com/shopping \
  https://jusomoa.site \
  https://puter.muhantube.com/auto; do
  code=$(curl -sk -o /dev/null -w "%{http_code}" --max-time 5 "$url" 2>/dev/null || echo "FAIL")
  echo "$code  $url"
done
```
