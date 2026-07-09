---
name: tailwind-css-build
description: Convert Tailwind CSS CDN to local build pipeline using Tailwind v4 CLI — scan HTML for used utilities, generate minified CSS, update CSP, deploy behind Caddy
---

# Tailwind CSS v4 Local Build Pipeline

Convert a page from Tailwind CDN (Play CDN, runtime parsing) to a pre-built local CSS file. Improves load speed, removes runtime overhead, eliminates CDN dependency.

## When to Use

- Current page loads Tailwind via `<script src="https://cdn.tailwindcss.com">`
- Need to reduce page load time / external dependencies
- Updating CSP to remove CDN hosts
- Production deployment

## Workflow

### 1. Install Tailwind v4 CLI

```bash
mkdir -p /tmp/tw-build && cd /tmp/tw-build
npm init -y
npm install tailwindcss @tailwindcss/cli
```

Verify: `npx tailwindcss --help` should show `tailwindcss v4.x`

### 2. Create Input CSS

```css
/* /tmp/tw-build/input.css */
@import "tailwindcss";
@source "/path/to/your/index.html";

/* Optional: custom theme colors (replace tailwind.config.js) */
@theme {
  --color-brand: #FF007A;
  --color-gold: #facc15;
}
```

**v4 vs v3 difference:** Tailwind v4 uses CSS-based `@theme` directive, NOT `tailwind.config.js`. Custom colors defined here generate utility classes like `bg-brand`, `text-gold` automatically.

### 3. Build Minified CSS

```bash
cd /tmp/tw-build
npx tailwindcss --input input.css --output tailwind.css --minify
```

**Output:** A single `tailwind.css` (~40-50KB for a typical landing page) containing **only** the utility classes actually used in the scanned HTML.

### 4. Deploy

```bash
cp /tmp/tw-build/tailwind.css /var/www/your-site/path/to/tailwind.css
```

### 5. Update HTML

Replace:
```html
<!-- REMOVE these two blocks -->
<script src="https://cdn.tailwindcss.com"></script>
<script>
tailwind.config = {
  theme: { extend: { colors: { brand: '#FF007A' } } }
}
</script>
```

With:
```html
<link rel="stylesheet" href="/path/to/tailwind.css">
```

### 6. Update CSP

Remove `cdn.tailwindcss.com` from `script-src` in your Content-Security-Policy:

```caddy
# BEFORE
Content-Security-Policy "... script-src 'self' ... https://cdn.tailwindcss.com; ..."

# AFTER
Content-Security-Policy "... script-src 'self' ... ; ..."
```

If using Font Awesome CDN (`cdnjs.cloudflare.com`), keep it in `style-src`:
```
style-src 'self' 'unsafe-inline' https://cdnjs.cloudflare.com;
```

### 7. Purge CDN Cache + Reload

```bash
# Cloudflare cache purge for new CSS file
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/YOUR_ZONE/purge_cache" \
  -H "X-Auth-Email: your@email.com" \
  -H "X-Auth-Key: YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"files":["https://your.site/tailwind.css","https://your.site/"]}'

# Reload Caddy
sudo systemctl reload caddy
```

## Verification

```bash
# Page loads
curl -s -o /dev/null -w "%{http_code}" https://your.site/path/
# -> 200

# CSS file accessible
curl -s -o /dev/null -w "%{http_code}" https://your.site/path/tailwind.css
# -> 200

# NO CDN requests for Tailwind
curl -s https://your.site/path/ | grep -c "cdn.tailwindcss.com"
# -> 0

# New design elements present (custom classes)
curl -s https://your.site/path/ | grep -c "your-custom-class"
# -> N (more than 0)
```

## Multiple HTML Files

To scan multiple files or a directory, use multiple `@source` directives:

```css
@import "tailwindcss";
@source "/var/www/site/page1.html";
@source "/var/www/site/page2.html";
@source "/var/www/site/html/";  /* scans all HTML files in directory */
```

## Pitfalls

- **Tailwind v4 uses @source directive** (not `content` config option from v3). `@source "/path/to/file.html"` tells the CLI what HTML to scan.
- **@theme is CSS-based** in v4. No more `tailwind.config.js` or `module.exports`.
- **Build is FAST** (~130ms) because v4's engine is Rust-based (Lightning CSS).
- **Custom colors defined via @theme** generate utility classes (`bg-brand`, `text-gold`) automatically — no need for `safeList`.
- **The tailwind.config.js script tag** in HTML (used by Play CDN) must be removed; v4 CLI ignores it.
- **Remove both CDN script AND config script together** — the Play CDN uses two blocks: `<script src="cdn.tailwindcss.com">` + `<script>tailwind.config = {...}</script>`. Both must be removed and replaced with a single `<link>` to the local CSS file.
- **Font Awesome CDN** (`cdnjs.cloudflare.com`) is a separate concern from Tailwind. If the page uses Font Awesome icons, keep its CDN link or download locally.
- **CSP update is a two-step process**: remove `cdn.tailwindcss.com` from `script-src`, but ADD `https://cdnjs.cloudflare.com` to `style-src` if Font Awesome is used, and keep Google Fonts CDN hosts (`fonts.googleapis.com`, `fonts.gstatic.com`) in `style-src`/`font-src`/`connect-src`.
- **IFRAME or script CSP directives** may block Google Fonts at runtime if `connect-src` doesn't include `fonts.gstatic.com` — Flutter/CanvasKit apps load fonts via fetch.
- **Cloudflare cache purge must include the new CSS path** — after deploying, purge both the page URL and the new `/path/to/tailwind.css` URL.
