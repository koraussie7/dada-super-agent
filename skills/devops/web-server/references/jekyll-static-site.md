# Jekyll Static Site on Remote Server + Nginx + Free DDNS

Jekyll-based promotional/landing page deployed on a remote server with Nginx reverse proxy and a free DDNS (nip.io or duckdns.org).

## Workflow Overview

```
Local/Current Machine
  → SSH to remote server (target IP)
    → Install Ruby + Jekyll
      → jekyll new <site-name>
        → Customize index.html (YAML frontmatter: layout: null)
          → jekyll build (generates _site/)
            → Configure Nginx site block
              → Set up free DDNS
                → curl test
```

## Prerequisites

- SSH access to the target server (`root@<IP>`)
- Nginx already installed on target

## Step-by-Step

### 1. Install Ruby + Jekyll on Remote Server

```bash
ssh root@<TARGET_IP> "apt-get update -qq && apt-get install -y -qq ruby-full ruby-bundler build-essential"
ssh root@<TARGET_IP> "gem install jekyll bundler --no-document"
```

### 2. Create Jekyll Site

```bash
ssh root@<TARGET_IP> "cd /var/www && jekyll new <site-name> --force"
```

⚠️ **Key pitfall: remove conflicting files before building.**

Jekyll's `new` command creates `index.markdown`, `404.html`, `about.markdown`, and `_posts/`. If you replace `index.html` with your own, the Jekyll build produces a **1-byte `_site/index.html`** because:
- Two sources (your `index.html` and `index.markdown`) both want to write to `_site/index.html`
- Jekyll reports: `Conflict: The following destination is shared by multiple files`
- The default `layout: home` / `layout: page` / `layout: default` does not exist unless you create `_layouts/`

**Fix:** Delete the conflicting sources and build with `layout: null`:

```bash
ssh root@<TARGET_IP> "cd /var/www/<site-name> && rm -f index.markdown 404.html about.markdown && rm -rf _posts/ _site/*"
```

### 3. Write the Landing Page

**⚠️ Critical: Complete HTML document required.**

With `layout: null`, Jekyll does NOT wrap your content in any scaffolding. Your source file must contain the COMPLETE HTML document including `<!DOCTYPE html>`, `<html>`, `<head>`, `<body>` tags. If you only include the body content (e.g., just `<style>` and `<section>` tags without wrapping), the browser will render the page incorrectly — text may appear broken, CSS may not apply properly, and the page won't pass HTML validation.

**Always include the full document structure:**
```html
<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Page Title</title>
  <!-- CSS, fonts, etc. -->
</head>
<body>
  <!-- Your content here -->
</body>
</html>
```

**⚠️ Quoting challenge:** SSH heredocs with HTML containing parentheses and template strings (`$uri`) need careful escaping.

**Two reliable approaches:**

**A) Write locally, scp to server:**

```python
# In execute_code (Python):
content = """---
layout: null
---

<!DOCTYPE html>
<html lang="ko">
<head>...</head>
<body>...</body>
</html>"""
with open("/tmp/site_index.html", "w") as f:
    f.write(content)
```

Then scp:

```bash
scp /tmp/site_index.html root@<IP>:/var/www/<site-name>/index.html
```

**B) Use base64 on server to avoid quoting hell:**

```bash
base64_content=$(base64 -w0 /path/to/local/index.html)
ssh root@<IP> "echo '$base64_content' | base64 -d > /var/www/<site-name>/index.html"
```

### 3b. Adding Google Fonts for Korean Text

For clean Korean text rendering, import **Inter** (sans-serif) from Google Fonts. Use the preconnect + preload pattern for non-blocking load:

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
```

In CSS, set Inter as the primary font with Korean-friendly fallbacks:
```css
body{font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
```

Note: Inter renders Korean characters cleanly. The stack `Inter → -apple-system → BlinkMacSystemFont → Segoe UI → sans-serif` provides good Korean rendering across platforms.

### 4. Build

```bash
ssh root@<TARGET_IP> "cd /var/www/<site-name> && jekyll build"
```

Verify output size: `wc -c _site/index.html` — should be > 1 KB, NOT 1 byte.

### 5. Configure Nginx

Create `/etc/nginx/sites-enabled/<site-name>`:

```nginx
server {
    listen 80;
    server_name <YOUR_DDNS_DOMAIN>;

    root /var/www/<site-name>/_site;
    index index.html;

    location / {
        try_files $uri $uri/ =404;
    }

    gzip on;
    gzip_types text/plain text/css application/javascript image/svg+xml;
    gzip_min_length 1000;

    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    location ~* \.(css|js|png|jpg|jpeg|gif|ico|svg|woff2?)$ {
        expires 7d;
        add_header Cache-Control "public, immutable";
    }
}
```

Test and reload:

```bash
ssh root@<TARGET_IP> "nginx -t && nginx -s reload"
```

### 6. Free DDNS Setup

Two options:

**A) nip.io (instant, no registration)**

Just use `http://<IP-DASHES>.nip.io/` — e.g. `http://185-55-240-110.nip.io/`
Resolves to the IP automatically. No setup needed.

**B) DuckDNS (requires OAuth signup)**

1. Sign in at duckdns.org with Google/GitHub/Twitter
2. Create a subdomain (e.g. `mypromo`)
3. Get your token from the account page
4. Set up cron to update IP:
```bash
echo "*/5 * * * * curl -s 'https://www.duckdns.org/update?domains=YOURDOMAIN&token=YOURTOKEN&ip=' >/dev/null" | crontab -
```

Then set `server_name yourdomain.duckdns.org;` in nginx.

### 7. Verify

```bash
# Content check
curl -s "http://<DDNS_DOMAIN>/" | head -5

# Size check
curl -s -o /dev/null -w "HTTP %{http_code} · %{size_download} bytes\n" "http://<DDNS_DOMAIN>/"

# Full headers
curl -sI "http://<DDNS_DOMAIN>/"
```

## Common Pitfalls

| Symptom | Cause | Fix |
|---------|-------|-----|
| `_site/index.html` is 1 byte | Two source files conflict + no layout | Remove `index.markdown`, use `layout: null` |
| Curl returns 1 byte from nginx | Same as above — empty built file | Rebuild after fixing source |
| `bash: syntax error near unexpected token `('`` | Parentheses in HTML inside SSH heredoc | Use local write + scp instead |
| `Content-Length: 1` | File is almost empty from Jekyll build | Check `wc -c _site/index.html` on server |
| nip.io domain works locally but not externally | Firewall blocking port 80 | Check `ufw status` on server |
| Cannot access duckdns.org | Requires OAuth | Use nip.io for instant setup |
