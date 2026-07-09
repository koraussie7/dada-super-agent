# Astro Static Site on Remote Server + Nginx

Deploying a static landing page built with Astro on a remote server behind Nginx, with free DDNS via nip.io.

## Workflow Overview

```
Local HTML source → Write .astro page → scp to server → npx astro build → Nginx serves dist/
```

## Prerequisites

- SSH access to the remote server
- Node.js installed (check: `node --version`, `npm --version`)
- Nginx installed and running

## Project Setup

### 1. Create project directory and install Astro

```bash
ssh root@<SERVER_IP> "mkdir -p /var/www/<project-name> && cd /var/www/<project-name> && npm init -y && npm install astro@latest"
```

### 2. Create project structure

```bash
ssh root@<SERVER_IP> "cd /var/www/<project-name> && mkdir -p src/pages src/components public"
```

### 3. Create `astro.config.mjs`

```js
import { defineConfig } from 'astro/config';
export default defineConfig({
  site: 'http://<YOUR-DOMAIN>',
  output: 'static',
  build: {
    format: 'file'
  }
});
```

Use `format: 'file'` to output clean `/index.html` instead of `/index.html/index.html`.

### 4. Create the page `src/pages/index.astro`

The `.astro` file uses YAML frontmatter (between `---` delimiters) at the top, followed by HTML/JS/CSS. A minimal page:

```astro
---
// Component logic (JS/TS) goes here
---
<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Your Site</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
  <style>
    /* All CSS goes here — Astro will extract it into a separate file at build time */
  </style>
</head>
<body>
  <!-- HTML content -->
  <script>
    // Client-side JS
  </script>
</body>
</html>
```

Key points:
- Astro automatically extracts `<style>` blocks into a separate CSS file (`/_astro/index.xxx.css`) during build
- `<script>` blocks are bundled and minified
- No need for `layout: default` or Jekyll-style frontmatter — the page is self-contained
- Full `<html>`, `<head>`, `<body>` structure is required for proper rendering

### 5. Build

```bash
ssh root@<SERVER_IP> "cd /var/www/<project-name> && npx astro build"
```

Output goes to `dist/`:
```
dist/
├── _astro/
│   └── index.xxx.css    ← Extracted CSS (Astro component-scoped)
├── index.html            ← Minified HTML output
```

### 6. Configure Nginx

```nginx
server {
    listen 80;
    server_name <YOUR-DOMAIN>;

    root /var/www/<project-name>/dist;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    # Gzip
    gzip on;
    gzip_types text/plain text/css application/javascript image/svg+xml;
    gzip_min_length 1000;

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    # Cache static assets
    location ~* \.(css|js|map)$ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
```

### 7. Test and reload

```bash
ssh root@<SERVER_IP> "nginx -t && nginx -s reload"
curl -s "http://<YOUR-DOMAIN>/" | head -5
```

## Free DDNS with nip.io

[nip.io](https://nip.io) provides free wildcard DNS that resolves any `IP-ADDRESS.nip.io` to that IP. No registration needed.

```
185-55-240-110.nip.io  →  resolves to  185.55.240.110
```

**Usage:** Use `185-55-240-110.nip.io` as your `server_name` in Nginx and as the domain for testing. Just replace dots with hyphens.

| Feature | nip.io | DuckDNS |
|---------|--------|---------|
| Registration | None | OAuth (Google/GitHub/Twitter) |
| Setup time | Instant | Need to create account |
| Custom domain | No (IP-based only) | Yes (`xxx.duckdns.org`) |
| Reliability | Well-established | Well-established |
| Use case | Testing, dev, demos | Production-friendly |

## Migrating from Jekyll to Astro

1. Back up the Jekyll source: `cp -r /var/www/<old-site> /var/www/<old-site>-bak`
2. Create Astro project in a fresh directory (don't reuse Jekyll dir)
3. Copy the HTML content from Jekyll's `index.html` into Astro's `src/pages/index.astro`
4. Add `---` frontmatter delimiters at the top of `.astro` file
5. Remove Jekyll-specific YAML frontmatter (`layout:`, `title:`, etc.)
6. Ensure proper `<html>`, `<head>`, `<body>` structure
7. Run `npx astro build`
8. Update Nginx `root` to point to `dist/`
9. Remove old Jekyll `_site/` directory and source files if no longer needed

**Key differences from Jekyll:**
- No `_config.yml` — use `astro.config.mjs` instead
- No `_layouts/` directory — each page is self-contained
- No `_posts/` — Astro doesn't have a built-in blog unless you add a collection
- CSS is auto-extracted to separate files by Astro (no inline CSS in output)
- Build output goes to `dist/`, not `_site/`

## Common Pitfalls

- **CSS not applying** — If Astro component-scoped CSS breaks your page, ensure you use `<style>` inside the `.astro` file (it gets extracted correctly) or use `<style is:global>` for global styles.
- **Font not loading** — Check if the remote server can reach Google Fonts CDN. Add `connect-src` and `font-src` directives in CSP if using Content-Security-Policy headers.
- **Missing DOCTYPE** — Always start with `<!DOCTYPE html>` or Astro may produce unexpected output.
- **File too small after build** — If output is ~1 byte, the `.astro` file is empty or the build failed. Check `npx astro build` logs for errors.
- **Nginx `$uri` in heredoc** — When writing Nginx config via SSH heredoc, escape `$uri` as `\$uri` to prevent shell variable expansion.
