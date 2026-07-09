# Dada Video Money (byse) — Deployment Reference

## Domain Architecture
```
privseai.com, social.privseai.com  → Caddy  → /var/www/privseai/ (menu app + static)
muhantube.com                       → Caddy  → localhost:8200 (FastAPI app)
universe.privseai.com               → Caddy  → localhost:3000
```

## FastAPI App (muhantube.com)
- **Root**: `/root/byse/`
- **Entry point**: `run.py` (uvicorn on 127.0.0.1:8200)
- **systemd**: `byse.service` (Type=simple, WorkingDirectory=/root/byse, ExecStart=venv/bin/python run.py)
- **Framework**: FastAPI + Jinja2
- **Theme**: Dark (#0b0f1a bg, #6366f1 indigo accent)

## Caddyfile Structure (muhantube.com)
```
muhantube.com {
    handle_path /static/* {
        root * /root/byse/app/static
        file_server
    }
    handle_path /videos/* {
        root * /mnt/storage/videos
        file_server
    }
    handle {
        reverse_proxy localhost:8200
    }
}
```

## Menu System (privseai.com)
- **Shell**: `/var/www/privseai/menu/_shared/shell.html` — shared HTML template
- **JS**: `menu.js` — DOM renderer, reads `MENU_DATA` + `MENU_THEMES` globals
- **Data**: `menu-data.js` — 5 menu configs (theme/colors)
- **CSS**: `menu.css` — structural styles only, colors via CSS variables
- **Per-menu**: `menu{1,2,3,4,5}/index.html` → symlink to shell.html
- **Root URL**: 308 redirect `/` → `/menu1/`
- **Dock**: 5 icons in fixed bottom bar
- **Service count**: Displayed as "N services · privseai.com" in header (auto-counts SECTIONS apps)

### Adding a New App to Menu
1. Add entry to `SECTIONS` apps array in `menu.js` with icon, label, href, color class
2. Add entry to `DOCK` array (optional, for bottom dock)
3. Add CSS class `.i-<name>` in `menu.css` for the gradient background
4. Add SVG reference icon in `_shared/icons/<name>.svg` (optional, for documentation)
5. If serving a new path, add Caddy `handle_path` block and `chmod 644` the files

### Section 1: 🪐 DADA (핵심 서비스)
| Icon | Label | URL | CSS Class |
|------|-------|-----|-----------|
| 🟣 | Universe | universe.privseai.com | i-uni |
| 💰 | Video Money | muhantube.com | i-money |
| 🎬 | DTube | universe.privseai.com/dtube/ | i-dtube |
| 🐘 | Mastodon | privseai.com | i-masto |
| 🔗 | DADA Main | dada.privseai.com | i-dada |
| 💬 | 다낭업소록 | privseai.com/danang/ | i-hermes |
| 📡 | Live | live.privseai.com | i-live |
| 💸 | Payment | payment.kbizlink.com/payment/ | i-pay |
| 👁️ | DADA Protocol | privseai.com/vision | i-dada |

### Section 2: 📱 소셜 (숏폼 & 미디어)
| Icon | Label | URL | CSS Class |
|------|-------|-----|-----------|
| 🎵 | Loops | loops.privseai.com | i-shorts |
| 🎥 | PeerTube | peertube.kbizhub.com | i-peertube |
| 📺 | NSPO TV | nspotv1.com/tv | i-tv |

### Section 3: 🛠 도구 (앱 & 유틸리티)
| Icon | Label | URL | CSS Class |
|------|-------|-----|-----------|
| 📦 | Apps | app.privseai.com | i-apps |
| 💳 | Pay | pay.privseai.com | i-pay |
| 💱 | **환율계산기** | privseai.com/currency/ | i-currency |
| 🛍 | Shopping | api.privseai.com/#/shopping | i-shopping |
| 🔗 | 다링크 | jusomoa.site | i-dalink |
| 🖥 | Puter | puter.muhantube.com/auto | i-puter |
| 🤖 | DADA Bot | app.privseai.com/#/auth | i-bot |

### Dock Icons
| Icon | URL | CSS Class |
|------|-----|-----------|
| 🐘 | privseai.com | i-masto |
| 🟣 | universe.privseai.com | i-uni |
| 💰 | muhantube.com | i-money |
| 🎬 | universe.privseai.com/dtube/ | i-dtube |
| 📦 | app.privseai.com | i-apps |

## Da Nang App (Danang Chat / 다낭단톡방)
- **Port**: 8771 (Python app, PID verified)
- **URL**: `https://privseai.com/danang/`
- **Caddy**: `handle /danang/* { reverse_proxy 127.0.0.1:8771 }`
- **Trailing-slash redirect**: `redir /danang /danang/ 308` (needed because only `/danang/*` matcher exists)
- **Title**: 다낭단톡방 - Danang Chat (KakaoTalk-style UI)

## Git
- `/root/byse/` → git init, branch `main`, remote `origin` (koraussie7/byse).
- Uses `.gitignore` excluding venv, pycache, .env, etc.
