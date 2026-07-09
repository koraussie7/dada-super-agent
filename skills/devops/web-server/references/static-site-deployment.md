# Static Site Deployment (Jekyll/Astro/Next.js)

Deploying static or SSR sites on remote servers with nginx/Caddy.

## Static Site Workflow

### Jekyll
```bash
gem install jekyll bundler --no-document
cd /var/www && jekyll new <project> --force
# Create index.html with layout: null (self-contained HTML)
cd <project> && jekyll build
# Output: _site/
```

### Astro
```bash
mkdir <project>/src/pages && cd <project>
npm init -y && npm install astro@latest
# Create src/pages/index.astro
npx astro build
# Output: dist/
```

### nginx config for static sites
```nginx
server {
    listen 80;
    server_name <domain>;
    root /var/www/<project>/_site;  # or dist/ for Astro
    index index.html;
    location / { try_files $uri $uri/ /index.html; }
    gzip on;
    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
}
```

## Free DNS

- **nip.io**: `XXX-XXX-XXX-XXX.nip.io` → resolves to `XXX.XXX.XXX.XXX`. No registration needed.
- **DuckDNS**: `xxx.duckdns.org`. Supports TXT records. Requires browser OAuth registration.

## Cloudflare DNS API

**Token format:** `cfut_xxxxxxxx` (Bearer auth). Requires `#dns_records:edit` permission.

**Important:** Cloudflare API tokens do NOT support PATCH on DNS records (error 10405). Use DELETE + CREATE:
```http
DELETE /zones/{zone_id}/dns_records/{record_id}
POST /zones/{zone_id}/dns_records  {"type":"A","name":"...","content":"...","proxied":true}
```

## Next.js SSR Deployment with PM2

```bash
source ~/.nvm/nvm.sh && nvm use 20
cd /path/to/nextjs-app
npm install && npm run build
pm2 start npm --name "my-app" -- start -- -p 3001
pm2 save
```

## Complete HTML Structure Requirement

⚠️ **Always include the full HTML document envelope** (`<!DOCTYPE html>`, `<html>`, `<head>`, `<body>`). Missing tags cause text rendering issues.

## Pitfalls

- **Jekyll layout conflict**: `layout: null` + no `_layouts/` dir → output is 1 byte. Use self-contained HTML.
- **Jekyll file conflict**: `index.html` + `index.markdown` → both write to `_site/index.html`. Remove markdown.
- **nip.io needs port 80**: No HTTPS by default. Use existing SSL cert or Let's Encrypt.
- **Proprietary backends**: Many "open source" projects open-source frontend only. Check README for API licensing.
