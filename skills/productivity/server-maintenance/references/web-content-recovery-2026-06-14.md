# Web Content Recovery & Menu Modification — 2026-06-14

## Part 1: Restoring `privseai.com/vision`

### Problem
`https://privseai.com/vision/` returned 404. Caddyfile route pointed to `/var/www/privseai/vision/` but the directory was missing.

### Investigation

1. **Active web server check:**
   ```bash
   ss -tlnp | grep -E ":80\s|:443\s"
   # → caddy (pid=5829) on both ports; nginx configs exist but are inactive
   ```

2. **Caddy route found:**
   ```bash
   cat /etc/caddy/Caddyfile | grep -B2 -A20 "privseai.com {"
   # → handle_path /vision* { root * /var/www/privseai/vision; file_server }
   ```
   The nginx config had a separate `/vision` route pointing to `/var/www/html/vision/` — also missing.

3. **Backup search:**
   ```bash
   find /mnt/storage -type d -name "vision" 2>/dev/null
   # → /mnt/storage/privseai/vision/  ← FOUND
   ```

4. **Restore:**
   ```bash
   mkdir -p /var/www/privseai/vision
   cp /mnt/storage/privseai/vision/index.html /var/www/privseai/vision/
   cp /mnt/storage/privseai/vision/tailwind.css /var/www/privseai/vision/
   ```

5. **Verify:**
   ```bash
   curl -s -o /dev/null -w "HTTP %{http_code}" https://privseai.com/vision/
   # → HTTP 200, 26808 bytes
   ```

### Key insight
The storage directory `/mnt/storage/privseai/` mirrors the active web directory structure under `/var/www/privseai/`. When a web directory is deleted, check the corresponding path under `/mnt/storage/` first.

---

## Part 2: DADA Protocol icon link in the menu

### Goal
Add a "DADA Protocol" icon link to `https://privseai.com/` that points to `https://privseai.com/vision/`.

### Architecture
The root page (`privseai.com/`) serves `/var/www/privseai/menu1/index.html` — a minimal shell that loads:
- `/menu/_shared/menu-data.js` — defines menu items (`MENU_DATA`), themes (`MENU_THEMES`)
- `/menu/_shared/menu.js` — renders `SECTIONS` and `DOCK` arrays as DOM elements

### Steps taken

1. **Add SVG icon:**
   Created `/var/www/privseai/menu/_shared/icons/vision.svg` (48x48 viewBox, white stroke, diamond+eye shape).

2. **Edit menu.js** — added a new entry in the "🪐 DADA" `SECTIONS` array:
   ```javascript
   { icon: img("vision"), label: "DADA Protocol", href: "https://privseai.com/vision", color: "i-dada" }
   ```

3. **Fix file permissions:**
   ```bash
   chmod 644 /var/www/privseai/menu/_shared/icons/vision.svg
   ```
   (SVG created with 600 permissions by `write_file`; Caddy/nginx needs world-read)

4. **Verify:**
   ```bash
   curl -s -o /dev/null -w "HTTP %{http_code}" https://privseai.com/menu/_shared/icons/vision.svg
   # → HTTP 200
   curl -s https://privseai.com/menu/_shared/menu.js | grep "DADA Protocol"
   # → found
   ```

### SVG style reference
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="48" height="48">
  <path d="..." stroke="white" stroke-width="2.5" fill="none" stroke-linejoin="round"/>
</svg>
```
All icons in the menu share: 48x48 viewBox, `stroke="white"`, `fill="none"`, monochrome style.

---

## Part 3: Finding old `kbizlink.com` content

### Discovery
The user asked about "previous contents" of `kbizlink.com`. The live site at Cloudflare serves the USDT Premium Tracker. To find the old version:

1. **Checked local web server configs:**
   ```bash
   grep -r "kbizlink\|kbizhub" /etc/caddy/ /etc/nginx/
   # → Caddyfile.kbizhub exists; nginx kbizhub-8080 config; postfix aliases
   ```

2. **DNS check:**
   ```bash
   nslookup kbizlink.com
   # → 104.21.52.188, 172.67.202.220 (Cloudflare)
   ```

3. **Local content search:**
   ```bash
   ls /var/www/ | grep kbiz
   # → kbizhub/, kbizhub-new/
   find /mnt/storage -name "*kbiz*" -maxdepth 4
   # → /mnt/storage/kbizhub/  ← Hugo project!
   ```

4. **Hugo project analysis:**
   ```bash
   cat /mnt/storage/kbizhub/hugo.toml
   # baseURL = "https://kbizhub.com"; title = "K-Biz Hub"; theme = "tella"
   find /mnt/storage/kbizhub/content/ -type f
   # → _index.md, about.md
   ls /mnt/storage/kbizhub/public/
   # → Built HTML with blog, services, about pages
   ```

### Old site structure
| Path | Description |
|------|-------------|
| `/mnt/storage/kbizhub/` | Hugo project root |
| `/mnt/storage/kbizhub/hugo.toml` | Config: baseURL=https://kbizhub.com, theme=tella |
| `/mnt/storage/kbizhub/content/` | Markdown source (about.md, _index.md) |
| `/mnt/storage/kbizhub/public/` | Built static site output |
| `/mnt/storage/kbizhub/themes/tella/` | Hugo theme used |

### Result
The old `kbizhub.com` / `kbizlink.com` was a Hugo-built Korean business platform landing page with blog, services, and about sections. It was replaced by the current USDT Premium Tracker dashboard hosted on Cloudflare.

### Search methodology for old website versions
1. DNS check to determine if hosted locally or externally
2. Web server config grep (Caddyfile, nginx sites)
3. `/var/www/` directory listing for relevant folders
4. `/mnt/storage/` tree for Hugo/Jekyll projects and build outputs
5. Git repos (`find /root -name ".git"` + commit history search)
6. Postfix/email aliases for related domain names
7. Wayback Machine (returned no results for kbizlink.com)
