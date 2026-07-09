# DADA Universe Menu System Architecture

## Overview

The DADA Universe Menu is an iOS SpringBoard-style app launcher landing page at `privseai.com/menu1/` through `/menu5/`. It serves as the main entry point to all DADA ecosystem services.

### Architecture

```
/var/www/privseai/
  menu1/                          ← theme: yellow, primaryLink: Mastodon Home
    index.html → ../menu/_shared/shell.html  (symlink)
    data.json                     ← Korean business directory (Da Nang)
  menu2/-menu5/                   ← other themes (cyan, pink, purple, sunset)
  menu/
    _shared/
      shell.html                  ← HTML skeleton (meta, SEO, GA4)
      menu.css                    ← Theme-driven CSS (structure only)
      menu.js                     ← DOM renderer (grid, dock, clock, primary CTA)
      menu-data.js                ← Theme config + service definitions
      icons/                      ← SVG icon files (universe.svg, mastodon.svg, etc.)
```

### Menu Theme System

5 themes defined in `menu-data.js`, accessible at `/menu1/` through `/menu5/`:

| ID | Theme | Background Gradient | Primary Link | Use Case |
|----|-------|--------------------|-------------|----------|
| 1 | **yellow** | `#fef01b→#f9d423→#ffe082→#fff8e1` | Mastodon `/home` | Main DADA Universe |
| 2 | **cyan** | `#e0f7fa→#80deea→#00bcd4→#e0f7fa` | Photos `/public/local?media=1` | Gallery focus |
| 3 | **pink** | `#fce4ec→#f8bbd0→#f48fb1→#fce4ec` | Music `/explore/tags/음악` | Music focus |
| 4 | **purple** | `#f3e5f5→#ce93d8→#9c27b0→#f3e5f5` | Daily `/public/local` | General |
| 5 | **sunset** | `#fff3e0→#ffcc80→#ff9800→#fff3e0` | Profile `/@dada` | Profile focus |

Each theme injects CSS vars via JavaScript (`menu.js`) for:
- `--bg-gradient`, `--logo-start/mid/end`, `--h1-start/mid/end`, `--ear-start/end`

## Making Changes

### Add/Edit a Service in the Grid

Edit `menu-data.js` — the `SECTIONS` array inside `menu.js`:

```js
var SECTIONS = [
  {
    title: "🪐 DADA",
    sub: "핵심 서비스",
    apps: [
      { icon: img("universe"), label: "Universe",  href: "https://universe.privseai.com", color: "i-uni" },
      { icon: img("dtube"),    label: "DTube",     href: "https://universe.privseai.com/dtube/", color: "i-dtube" },
      // Add new service here:
      { icon: img("myservice"), label: "MyApp", href: "https://myservice.privseai.com", color: "i-masto" },
    ]
  }
];
```

1. Create SVG icon at `icons/myservice.svg` (white stroke, 24×24 viewBox)
2. Add `.i-myservice { background: linear-gradient(145deg, ...); }` to `menu.css`
3. Add entry in `menu.js` SECTIONS array
4. Update `shell.html` SEO meta if this is a major service

### Add a New Menu (menu6+)

1. Create directory `/var/www/privseai/menu6/`
2. Symlink index.html: `ln -sf /var/www/privseai/menu/_shared/shell.html menu6/index.html`
3. Add entry to `menu-data.js` with theme + primaryLink
4. Add Caddy route to Caddyfile:
```caddy
handle_path /menu6* {
    root * /var/www/privseai/menu6
    header Cache-Control "no-cache, no-store, must-revalidate"
    file_server
}
```

### Change Root Page from Mastodon to Menu

The root domain (`privseai.com`) previously redirected to Mastodon `/public/local`. To serve the DADA Universe menu as the homepage:

**Caddyfile** — replace the root redirect:
```caddy
# BEFORE (redirect to Mastodon):
redir / https://privseai.com/public/local 302

# AFTER (redirect to DADA Universe Menu):
redir / /menu1/ 302
```

Then reload Caddy:
```bash
sed -i 's|redir / https://privseai.com/public/local 302|redir / /menu1/ 302|' /etc/caddy/Caddyfile
caddy reload --config /etc/caddy/Caddyfile
```

**Mastodon remains accessible** at `/home`, `/public/local`, `/explore`, `/@username`, `/api/*`, etc.

### SVG Icon Guidelines

- White stroke paths (24×24 viewBox preferred)
- Place in `/var/www/privseai/menu/_shared/icons/`
- Loaded by `menu.js` function: `function img(n) { return '<img class="icon-svg" src="/menu/_shared/icons/' + n + '.svg" alt="">'; }`
- Icon container: 62×62px, border-radius: 16px, box-shadow with 145deg gradient
- SVG inside icon: 30×30px (.icon-svg class)
- Dock icon SVG: 24×24px
- Primary CTA icon SVG: 22×22px

## File Locations

| File | Path | Purpose |
|------|------|---------|
| shell.html | `/var/www/privseai/menu/_shared/shell.html` | HTML skeleton + SEO |
| menu.css | `/var/www/privseai/menu/_shared/menu.css` | Layout + design |
| menu.js | `/var/www/privseai/menu/_shared/menu.js` | DOM renderer + clock |
| menu-data.js | `/var/www/privseai/menu/_shared/menu-data.js` | Theme config + section data |
| Caddyfile | `/etc/caddy/Caddyfile` | Root redirect + route config |

## Pitfalls

- **menu.js matches URL path `/menu(\d)/`** — it only renders on `/menu1/`, `/menu2/`, etc. If you want the root `/` to render the menu directly, you need to redirect `/` → `/menu1/` in Caddy (via `redir / /menu1/ 302`), not by modifying menu.js.
- **Caddy `handle` ordering** — After adding root redirect, Mastodon routes (`/api/*`, `/public/*`, `/home`, etc.) must still be handled by Mastodon's reverse_proxy BEFORE the catch-all. Use `handle @mastodon_web` matchers for Mastodon paths.
- **SVG vs emoji** — User explicitly prefers SVG icons. Emoji in the menu grid is rejected as "촌스럽다". The dock and primary CTA should also use SVG.
- **Cache control** — Menu HTML/CSS/JS is served with `no-cache`. After changes, you can force-refresh the browser (no need to purge CDN).
