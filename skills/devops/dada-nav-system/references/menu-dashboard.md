# Menu Dashboard — privseai.com/menu

## Location
- **URL:** https://privseai.com/menu
- **Source file:** `/var/www/privseai/menu/index.html`
- **Served by:** Caddy (`handle_path /menu*` → `/var/www/privseai/menu`)
- **NOT in the git repo:** The menu page lives under `/var/www/privseai/menu/`, NOT in the `/var/www/dada-nav/` git repo. Only `dad-nav.js` and `dad-nav.css` are git-tracked. The menu page has no automatic versioning — must be manually synced.

## Purpose

Static HTML overview page showing the 마스토돈 메뉴 navigation system (1-12).

## Structure

The page has **FOUR sections** (restructured June 2026):

1. **📌 상단 네비게이션 (1-6)** — 마스토돈 메뉴 top nav items (DADA TOP, 홈, TV, 비디오, Apps, 다링크) — **parsed by dada-nav.js for dynamic nav injection**
2. **📱 하단 탭바 (7-12)** — 마스토돈 메뉴 bottom tab items (로그인, DADA BOT, 쇼핑, 숏츠, 송금, Puter) — **parsed by dada-nav.js for dynamic tab bar**
3. **마스토돈 메뉴 전체 (1-12)** — full reference list (documentation only)
4. **🌐 마스토돈 메뉴 URL (1-12)** — URL reference dashboard (replaced the old All Services section)

**Sections removed in June 2026 restructure:**
- DADA 앱 메뉴 (13-30) — Flutter internal nav, removed per "기본 메뉴항목 다 지우고"
- 전체 서비스 (All Services, 20 items) — replaced with 마스토돈 메뉴 URL section

## ⚠️ CRITICAL Rule

Sections 1 (sec-top) and 2 (sec-bottom) are **parsed by JavaScript** for dynamic nav injection. Never remove or rename their CSS classes (`.sec-top`, `.sec-bottom`) or their OL structure — the JS `parseMenuHTML()` depends on them.

Sections 3 and 4 are documentation only — safe to edit freely.

## Syncing: Three Files, Split Architecture

| File | Top Nav (1-6) Source | Bottom Tab (7-12) Source |
|------|---------------------|-------------------------|
| `menu/index.html` | `.sec-top` → OL | `.sec-bottom` → OL |
| `application.html.haml` | `.dada-nav-links` | `#dada-tabbar` |
| `dada-nav.js` | fetches sec-top from menu | fetches sec-bottom from menu |

When the user says anything about menu changes, check ALL three files are in sync.

## Update trigger

Every time nav items change, these files MUST be synced:

1. `/root/dada-universe/services/mastodon/application.html.haml` → top nav + bottom tab
2. `/var/www/privseai/menu/index.html` → sec-top (1-6) + sec-bottom (7-12) + sec-masto (1-12 full)
3. Update the "Updated" date at bottom of menu page
4. If HAML changed: `docker compose restart mastodon-web`
5. If only menu file changed: no restart needed

## Current menu state (June 2026)

### Section 1: Top Nav (1-6) — parsed by JS
 1. DADA TOP → app.privseai.com
 2. 홈 → privseai.com/@dada
 3. TV → nspotv1.com/tv/broadcast
 4. 비디오 → peertube.kbizhub.com
 5. Apps → app.privseai.com
 6. 다링크 → jusomoa.site

### Section 2: Bottom Tab (7-12) — parsed by JS
 7. 🔑 로그인 → app.privseai.com/#/auth
 8. 🤖 DADA BOT → app.privseai.com
 9. 🛒 쇼핑 → api.privseai.com/#/shopping
10. 📱 숏츠 → loops.privseai.com
11. 💸 송금 → pay.privseai.com
12. 🚀 Puter → puter.muhantube.com/auto

### Section 3: Mastodon Menu Full (1-12) — documentation
1-6: same as Section 1
7-12: same as Section 2

### Section 4: URL Dashboard (1-12)
All 12 items with label + URL (matching sections 1-3)
