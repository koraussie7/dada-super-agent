# DADA Vision Landing Page

## Location
- **URL:** `https://privseai.com/vision/` and `https://dada.privseai.com/`
- **Source:** `/var/www/privseai/vision/index.html`
- **Caddy config:** `handle_path /vision/*` in `privseai.com` block + separate `dada.privseai.com` subdomain block

## Features
- Dark glassmorphism design matching PRIVSE AI branding
- Neural network particle canvas background (hero section)
- Scroll-triggered reveal animations (fade-in/up)
- Gradient text effects (brand, gold, purple variants)
- 5-layer Architecture section
- Revenue calculator (interactive slider)
- Whitepaper modal overlay
- i18n support (KO/EN/VI/MY/ZH/ES/ID/FR)
- Mobile hamburger menu with language selector
- Tailwind CSS v4 local build (no CDN)

## Performance
- Tailwind CDN replaced with local build via v4 CLI (`@source` + `@theme`)
- CSS file: `/vision/tailwind.css` (~44KB minified)
- Font Awesome + Google Fonts loaded from CDN (valid CSP)

## Subdomain Setup
- `dada.privseai.com` A record → 185.55.243.225 (Cloudflare proxied)
- Caddy uses Let's Encrypt cert from `privseai.com` wildcard
- Same root directory as `/vision/` path
