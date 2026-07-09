# DADA Universe Shell — Custom Domain Deployment

Deploying the DADA Universe shell (menu.js renderer) on a custom domain root without redirect.

## Background

The DADA Universe shell at `privseai.com/menu1/` is a self-contained HTML+CSS+JS page that loads from `/menu/_shared/menu.css`, `menu-data.js`, and `menu.js`.

## The Constraint

`menu.js` checks `location.pathname.match(/^\/menu(\d)\/?$/)` — only renders on `/menu1/`, `/menu2/`, etc. Root path `/` produces a blank page.

## The Fix: Inline Renderer

**Do NOT redirect** — user said "리다이렉트 말고" (no redirect).

Copy the full `menu.js` rendering logic inline with `var id = "1"` hardcoded. Remove the pathname check entirely.

**What changes:**
1. `var id = "1";` replaces the pathname-based detection
2. Everything else stays (SVG logo, sections, dock, clock, theme injection)

**Shared assets** (both domains serve via Caddy `/menu/*` handler):
- `/menu/_shared/menu.css`, `menu-data.js`, `icons/*.svg`

## Caddy Pattern

```
handle_path /menu/* {
    root * /var/www/privseai/menu
    file_server
}
handle {
    root * /var/www/kbizhub   # custom domain dir
    file_server
}
```

## Verification

- Browser URL = `https://kbizhub.com/` (not `/menu1/`)
- 21 elements rendered (logo, links, sections, dock)
- No console errors
