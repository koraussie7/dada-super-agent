---
name: dada-web-ui
title: DADA Universe Web UI
description: Build web UIs matching the DADA Universe design language (iOS-style, frosted glass, yellow gradient, specific icon gradients). Used for kbizhub.com, menu-1, and privseai.com subdomains.
---

# DADA Universe Web UI Design System

## When to Use
- Building or modifying any web UI for Danang's ecosystem
- Creating pages that must match `privseai.com/menu1/` exactly (DADA Universe — yellow iOS-style)
- Any task described with "menu-1처럼", "아이폰스타일", "DADA Universe"
- **Beware:** Danang's ecosystem also includes the **KakaoTalk-style** 다낭 업소광고판 project (`privseai.com/danang/`) which uses an entirely different design language (green chat-room style, NOT DADA yellow). See `references/kakaotalk-style-ui.md` or use this skill's original design specs. When the user says "처음에 만든 UI로 복구" for that project, check `/root/obsidian-vault/다낭 업소광고판 플랜.md` for the original source.

## Canonical Reference
- **Reference UI**: `https://privseai.com/menu1/` (DADA Universe)
- **CSS source**: `https://privseai.com/menu/_shared/menu.css`
- All design decisions should match this page first. If unsure, load and inspect it.

## Design System Specs

### Page Background
```css
background: linear-gradient(180deg, #fef01b, #f9d423 40%, #ffe082 70%, #fff8e1) fixed;
```

### Text Colors
- Body text: `#3e2723` (dark brown)
- Dim text: `rgba(62,39,35,0.5)` or `#5d4037`
- Muted text: `rgba(62,39,35,0.4)` or `#8d6e63`

### Icon Grid Items
```css
width: 62px; height: 62px;
border-radius: 16px;
box-shadow: 0 4px 12px rgba(0,0,0,0.4);
```

### Icon Gradients (145deg, from actual menu.css)
Source of truth: `/var/www/privseai/menu/_shared/menu.css`

| Class | Gradient |
|-------|----------|
| `.i-uni` | `#ffb300, #ff8f00, #ffb300` |
| `.i-dtube` | `#ff6f00, #e65100, #bf360c` |
| `.i-masto` | `#7b1fa2, #4a148c` |
| `.i-dada` | `#00897b, #00695c, #004d40` |
| `.i-hermes` | `#ff7043, #e64a19, #ff7043` |
| `.i-live` | `#ff6f00, #e65100` |
| `.i-shorts` | `#3e2723, #ff8f00, #ffd54f` |
| `.i-pay` | `#43a047, #2e7d32` |
| `.i-puter` | `#6d4c41, #4e342e` |
| `.i-shopping` | `#ff8f00, #ff6f00` |
| `.i-tv` | `#4e342e, #3e2723` |
| `.i-dalink` | `#0d47a1, #002171` |
| `.i-bot` | `#7b1fa2, #4a148c, #7b1fa2` |
| `.i-apps` | `#00695c, #004d40` |
| `.i-peertube` | `#ffb300, #ff8f00` |
| `.i-danang` | `#4A7A3E, #2d5a25` |

### Theme Gradients (from menu-data.js MENU_THEMES)

| Theme | Background |
|-------|-----------|
| yellow | `linear-gradient(180deg,#fef01b,#f9d423 40%,#ffe082 70%,#fff8e1)` |
| cyan | `linear-gradient(180deg,#e0f7fa,#80deea 40%,#00bcd4 70%,#e0f7fa)` |
| pink | `linear-gradient(180deg,#fce4ec,#f8bbd0 40%,#f48fb1 70%,#fce4ec)` |
| purple | `linear-gradient(180deg,#f3e5f5,#ce93d8 40%,#9c27b0 70%,#f3e5f5)` |
| sunset | `linear-gradient(180deg,#fff3e0,#ffcc80 40%,#ff9800 70%,#fff3e0)` |

### Frosted Glass Cards
```css
background: rgba(255,255,255,0.55);
backdrop-filter: blur(20px);
border: 1px solid rgba(255,255,255,0.7);
border-radius: 16px;
padding: 16px 16px 8px;
box-shadow: 0 2px 20px rgba(0,0,0,0.08);
```

### iOS Dock
```css
position: fixed; bottom: 24px; left: 50%; transform: translateX(-50%);
display: flex; gap: 16px; padding: 12px 28px;
background: rgba(255,255,255,0.75);
backdrop-filter: blur(30px);
border-radius: 30px;
border: 1px solid rgba(255,255,255,0.9);
box-shadow: 0 4px 30px rgba(0,0,0,0.06);
```

### Category Filter Pills
```css
padding: 8px 18px; border-radius: 22px;
font-size: 14px; font-weight: 600;
background: rgba(255,255,255,0.6);
backdrop-filter: blur(20px);
border: 1px solid rgba(255,255,255,0.5);
color: rgba(62,39,35,0.6);
```
Active: `background: #fff; color: #3e2723; box-shadow: 0 2px 12px rgba(0,0,0,0.08);`

### Time Display
```css
font-size: 64px; font-weight: 200;
letter-spacing: -2px; color: rgba(62,39,35,0.7);
```

### iOS Bottom Sheet Modal
```css
background: rgba(255,255,255,0.92);
backdrop-filter: blur(30px);
border-radius: 20px 20px 0 0;
padding: 28px 24px 36px;
max-width: 420px;
```
Overlay: `background: rgba(0,0,0,0.3); backdrop-filter: blur(12px);`

## Menu Icon → Service Connection Workflow

**User preference signal (critical):** When the user says "기존ui 에 있는 메뉴아이콘에 서비스연결하는거지?" or anything similar that suggests they expected you to be working on existing links rather than writing a new plan → **IMMEDIATELY STOP ALL PLANNING.** You were writing a plan when you should have been verifying and fixing links. Abandon the plan document entirely. Go directly to Step 2 (verify all URLs). This is a first-class user correction — the user wants you to DO the work, not describe it.

When the user says "아이콘에 서비스 연결" or "메뉴 아이콘 연결", they mean: **each existing menu icon must link to a working backend service.** Do NOT write a plan document first — verify all links, fix broken ones, and report results.

### Step 1 — List all current icon links

Read the `SECTIONS` array in `menu.js` to get all current href URLs:

```bash
grep -oP 'href: "https?://[^"]+' /var/www/privseai/menu/_shared/menu.js
```

### Step 2 — Verify each URL with HTTP status check

```bash
# Quick bulk check (all 15 icons)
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

### Step 3 — Fix common broken-link patterns

| Symptom | Fix |
|---------|-----|
| `app.privseai.com` 404 | Change to `privseai.com/app/` (Flutter is at `/app*` path on main domain) |
| `app.privseai.com/#/auth` 404 | Change to `privseai.com/app/#/auth` |
| `api.privseai.com/#/shopping` 525 | Remove `#/` — use `api.privseai.com/shopping` |
| `dada.privseai.com` no response | Start FastAPI server (see Step 4 — DADA Main) |
| `live.privseai.com` 502 | OwnCast not installed — leave or add note |
| `peertube.kbizhub.com` 502 | PeerTube down — leave or update URL |
| **SVG icon returns empty/403** | Check permissions: `chmod 644` (Caddy runs as non-root, 600 prevents serving) |

**User correction signal:** If the user says "기존ui 에 있는 메뉴아이콘에 서비스연결하는거지?" or similar after you write a plan, they mean **"just fix the broken links, don't make a plan document."** Stop planning, verify all current links, fix what's broken, and report results.

### Step 4 — Fix backend services

**DADA Main (dada.privseai.com) — PM2 Python uvicorn crash fix:**
```bash
# Root cause: pm2 start was using "node" as interpreter for a Python uvicorn process.
# When uvicorn tries to import modules, it finds the wrong venv → ModuleNotFoundError.
# This causes the process to crash-loop (13+ restarts in 1 minute).

# Fix: Create a bash wrapper script so PM2 uses bash (not node) as the interpreter
cat > /root/dada-super-agent/start-server.sh << 'SCRIPT'
#!/bin/bash
cd /root/dada-super-agent/server
exec /root/dada-super-agent/.venv/bin/uvicorn --app-dir . app.main:app --host 0.0.0.0 --port 8000 --workers 1
SCRIPT
chmod +x /root/dada-super-agent/start-server.sh

# Delete old PM2 entry and recreate with bash interpreter
pm2 delete dada-server 2>/dev/null
pm2 start /root/dada-super-agent/start-server.sh --name dada-server --interpreter bash

# Verify: pm2 show dada-server → restarts should be 0
#          ss -tlnp | grep 8000 → should show uvicorn listening
```

**Hermes Dashboard (privseai.com/dashboard) startup:**
```bash
# Root cause: Default hermes dashboard binds to 127.0.0.1:9119 and checks Host header.
# When accessed through Caddy reverse proxy, the Host header is the domain name (e.g., privseai.com)
# → server returns 400 "Invalid Host header"

# Fix: Bind to 0.0.0.0 with --insecure flag to skip Host header validation
hermes dashboard --skip-build --host 0.0.0.0 --insecure --port 9119

# Caddy route (must be at root level, not nested inside another handle_path):
#   handle_path /dashboard* { reverse_proxy localhost:9119 }

# Verify: ss -tlnp | grep 9119 → should show hermes listening
#         curl -sk https://privseai.com/dashboard → should return HTML (not "Invalid Host header")
```

### Step 5 — Update menu.js URLs

Use `patch` tool with the exact string from the file (no backslash-escaping quotes):

```python
# App link: Change app.privseai.com → privseai.com/app/
# DADA Bot: Change app.privseai.com/#/auth → privseai.com/app/#/auth
# Shopping: Remove #/
```

### Step 6 — Add a NEW service icon to the menu

When the user asks to add a new service (e.g., 다낭정보, Pixelfed), the full workflow:

**1. Create SVG icon**
Create a clean white-stroke SVG (matching existing icons' style) at:
`/var/www/privseai/menu/_shared/icons/<name>.svg`

After creation, **fix permissions**:
```bash
chmod 644 /var/www/privseai/menu/_shared/icons/<name>.svg
```

**2. Add CSS gradient class**
In `/var/www/privseai/menu/_shared/menu.css`, add a new `i-<name>` class:
```css
.i-<name>   { background: linear-gradient(145deg, <color1>, <color2>); }
```
Pick colors matching the service's brand, at 145deg.

**3. Add to menu.js SECTIONS array**
In `/var/www/privseai/menu/_shared/menu.js`, add to the appropriate section:
```javascript
{ icon: img("<name>"), label: "표시명", href: "https://...", color: "i-<name>" },
```

**4. Verify**
- `curl -sk https://privseai.com/menu/_shared/icons/<name>.svg` → returns SVG content
- The menu page renders without JS errors (open in browser and check console)

## Common Pitfalls

### Patching SVG/Emoji Maps in JS
- SVG `"` inside single-quoted JS strings is valid but fragile
- **Always verify** with `node -e 'new Function(scriptContent)'` after patching
- JS syntax error → page renders completely blank, no visible error
- Use template literals (backticks) for SVG strings to avoid quote escaping issues

### New SVG File Served as Empty/403
When creating new icon SVGs, file permissions default to 600 (owner-only). Caddy runs as a different user, so the file serves as empty or 403. **Always run `chmod 644` after creating a new SVG icon.**

### PM2 Python Uvicorn via Shell Script
When PM2 runs a uvicorn server via `node /venv/bin/uvicorn`, the process uses "node" as interpreter. Python import paths break → ModuleNotFoundError → crash loop. **Always wrap in a bash script** and launch with `--interpreter bash`. See `references/service-connection-state.md` for the DADA Main fix.

### Hermes Dashboard — Host Header
Dashboard binds to 127.0.0.1 by default and validates Host header. Behind Caddy reverse proxy, the Host header is the domain → "Invalid Host header" → 400. **Start with `--host 0.0.0.0 --insecure`.** See `references/service-connection-state.md` for the full command.

### Never Invent Design
Danang explicitly rejects original design. Always:
1. Match DADA Universe (menu-1) exactly
2. Apply only what's asked per iteration
3. Don't skip ahead or add creative touches

### SVG over Emoji
- Emoji icons → user rejects as "촌스럽다" (uncool)
- Use white-stroke SVG icons instead
- Check `startsWith('<svg')` to detect SVG values, render as raw HTML not inside `<span>`
