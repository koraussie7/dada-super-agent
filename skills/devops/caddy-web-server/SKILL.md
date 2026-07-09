---
name: caddy-web-server
description: Configure and troubleshoot Caddy web server for static sites, SPA routing, reverse proxies, and multi-app subdirectory deployments.
version: 1.0.0
author: Hermes Agent
tags: [caddy, web-server, reverse-proxy, static-files, deployment, ssl]
---

# Caddy Web Server

Patterns for configuring Caddy v2 to serve multiple applications (static sites, SPAs, reverse proxies) from the same domain under different path prefixes.

## Key Concepts

### Path Matching: `handle` vs `handle_path`

Caddy has TWO path matcher variants that behave very differently:

| Directive | Path behavior | When to use |
|-----------|--------------|-------------|
| `handle /path/*` | **Preserves** the matched prefix in the file lookup | Serving pages from subdirectories (`/payment/` → looks for `/payment/index.html`) |
| `handle_path /path/*` | **Strips** the matched prefix before the file lookup | Serving assets from a flat root (`/payment/_astro/foo.css` → looks for `/_astro/foo.css`) |

**Critical nuance:** Switching between these two breaks path resolution silently. If `.html` pages work but `.css`/images return 0 bytes or 404, the wrong variant is being used.

#### Example: Astro static site under `/payment/`

```
# Page files — use handle (preserve /payment prefix so /payment/ finds payment/index.html)
handle /payment/* {
    root * /var/www/astro-payment
    file_server
}

# Asset files — use handle_path (strip prefix so /payment/images/x.jpg finds images/x.jpg)
handle_path /payment/_astro/* {
    root * /var/www/astro-payment
    file_server
}
```

**Pitfall:** If you use `handle_path` for the page block, `/payment/` serves the **root** `index.html` instead of `payment/index.html`. If you use `handle` for assets, `/payment/_astro/foo.css` looks for `payment/_astro/foo.css` instead of `_astro/foo.css`.

**🔴 File-extension edge case:** `handle_path /file*` on a URL like `/file.mp4` strips the matched prefix `file` but leaves `.mp4` as the remaining path. So it looks for `/{root}/.mp4` instead of `/{root}/file.mp4`. Always use `handle` (not `handle_path`) when serving a static file with an extension at a specific path:

```caddy
# ✅ CORRECT: handle preserves full path
handle /file.mp4 {
    root * /var/www/static
    file_server
}

# ❌ WRONG: handle_path strips "file" → looks for /.mp4
handle_path /file* {
    root * /var/www/static
    file_server
}
```

### SPA Fallback

For Flutter/React SPAs that handle client-side routing:

```
handle {
    @not_file {
        not file
    }
    rewrite @not_file /index.html
    file_server
}
```

This must come AFTER specific path handlers so they take priority.

### Redirections

```
redir /payment /payment/ 308   # Trailing slash redirect
```

## Static Site Deployment Checklist

1. **Build** the static site (e.g. `npx astro build`)
2. **Copy** output to the serving directory: `cp -r dist/* /var/www/app-name/`
3. **Verify** HTML serves correctly (`curl -sk https://domain.com/path/ | head -5`)
4. **Verify** CSS serves and has content (`curl -sk https://domain.com/path/_astro/foo.css | wc -c`)
5. **Reload** Caddy after config changes: `caddy fmt --overwrite /etc/caddy/Caddyfile && systemctl reload caddy` (or `caddy reload --config /etc/caddy/Caddyfile`)
6. **Hard refresh** browser (Ctrl+Shift+R) after deployment to bypass cache

## Complete Static Site Pattern

For a site with root redirect + Astro assets + sub-path pages:

```caddy
http://example.com:80 {
    # Root → sub-path redirect
    redir / /app/ 301

    # Astro assets (keep prefix — handle matches /_astro/*)
    handle /_astro/* {
        root * /var/www/public
        file_server
        header Cache-Control "public, max-age=31536000, immutable"
    }

    # Main app page (strip prefix — handle_path removes /app/)
    handle_path /app/* {
        root * /var/www/public/app
        file_server
        header Cache-Control "no-store, no-cache, must-revalidate"
    }

    # Favicon
    handle /favicon.ico {
        root * /var/www/public
        file_server
    }

    # Catch-all: other static files
    handle {
        root * /var/www/public
        file_server
    }

    encode gzip zstd
}
```

**Key distinction:**
- `handle /_astro/*` — preserves the prefix, finds `/var/www/public/_astro/file.css`
- `handle_path /app/*` — strips the prefix, finds `/var/www/public/app/index.html`
- `handle` (catch-all) — preserves prefix, for arbitrary files

## Adding a Subdomain for a New Service

When a new Docker Compose app (Sentry, Plausible, MinIO, etc.) is installed on the server and needs a web-accessible URL:

### Pattern

```caddy
sentry.privseai.com {
    reverse_proxy localhost:9000
    encode gzip zstd
}
```

**Save as a separate file** (e.g., `/etc/caddy/Caddyfile.sentry`) and import in the main Caddyfile:

```caddy
# /etc/caddy/Caddyfile
import Caddyfile.part
import Caddyfile.sentry
```

### Critical: DNS First

**Set up the DNS A record BEFORE reloading Caddy.** Caddy auto-fetches Let's Encrypt certificates on reload. If the DNS record doesn't point to the server yet, `acme` validation fails and Caddy falls back to `tls internal` (self-signed cert). If the domain is proxied through Cloudflare (orange cloud), Cloudflare will reject the self-signed cert with a **525 SSL handshake error**.

**Workflow:**
1. Add DNS A record (e.g., `sentry` → server IP) in Cloudflare dashboard or API
2. Wait 30-60 seconds for propagation
3. Add Caddyfile block → `systemctl reload caddy`
4. Verify: `curl -sI https://sentry.privseai.com/ | head -5`

### 🔴 Critical: Explicit `tls` Directive Overrides Auto-Provisioning

**Do NOT add a `tls /path/to/cert.pem /path/to/key.pem` directive to force a specific certificate** unless you have a very specific reason. Caddy's auto-TLS (Let's Encrypt) already handles certificate provisioning for all domains configured in site blocks.

**Wrong — explicit override causes TLS mismatch errors:**
```caddy
# ❌ BAD — forces privseai.com cert even when social.privseai.com is the domain
social.privseai.com {
    tls /etc/letsencrypt/live/privseai.com/fullchain.pem /etc/letsencrypt/live/privseai.com/privkey.pem
    reverse_proxy http://127.0.0.1:3000
}
```

**Result:** Caddy serves the `privseai.com` certificate for `social.privseai.com`. The cert's SAN does NOT include `social.privseai.com`. Browsers show `NET::ERR_CERT_COMMON_NAME_INVALID`. Cloudflare in Full (strict) mode returns **525 SSL handshake error**.

**Why:** Caddy's auto-TLS already obtained a valid cert for `social.privseai.com` (visible in its cert cache). But the explicit `tls` directive **overrides** the auto cert selection. Caddy uses exactly what you told it — the wrong cert.

**Correct — let Caddy auto-provision:**
```caddy
# ✅ GOOD — no tls directive, Caddy auto-provisions the correct cert
social.privseai.com {
    reverse_proxy http://127.0.0.1:3000
}
```

**When to use explicit `tls` anyway:**
- Your own CA / internal certs (non-Let's Encrypt)
- Wildcard certs from a third-party CA (but prefer Caddy's ACME for this too)
- Migration scenario where the old cert is still valid and you need zero-downtime cert swap

**Debugging tip:** Check what cert Caddy is actually serving:
```bash
echo | openssl s_client -connect YOUR_SERVER_IP:443 -servername your.domain.com 2>&1 | grep "subject="
```
If the subject CN doesn't match the domain, an explicit `tls` directive is likely overriding the auto cert.

### Alternate Subdomain with API Path Prefix

When a single app has both a frontend and API backend, serve them on the same subdomain by prefixing API routes:

```caddy
fan.privseai.com {
    tls internal

    # API backend — strip /api prefix before proxying
    handle /api/* {
        uri strip_prefix /api
        reverse_proxy localhost:5000
    }

    # Frontend (Next.js, static, etc.)
    reverse_proxy localhost:3001
}
```

**Key:** `uri strip_prefix /api` removes the `/api` prefix so `fan.privseai.com/api/authen/login` becomes `localhost:5000/authen/login`. Without this, the backend receives `/api/authen/login` and returns 404.

**API path bridging:** When frontend (built JS) expects different API paths than the backend provides, add an adapter controller on the backend side rather than rebuilding the frontend. Example: NestJS `@Controller('authen/email')` that wraps existing `auth/signin` and returns `{ code: 1101, data: { ... } }` format.

### ❌ AVOID: Inline `sed` Editing — High Corruption Risk

**`sed` is NOT safe for editing Caddyfiles.** This session proved that `sed -i` for inserting multi-line site blocks corrupts the file — it duplicates content, nests blocks inside each other, and inserts the same site block multiple times. Recovery requires full-file extraction and reconstruction.

**When it failed:** `sed -i '/^loops.*{/a\...'` inserted the new block after the OPENING line of the target site block rather than after the closing `}`, nesting the new block INSIDE the old one and corrupting both blocks. Caddy silently accepted the corrupted structure until reload, at which point every domain block was duplicated 10+ times.

**Safe alternatives (in preference order):**

1. **Separate import file** (safest):
   ```bash
   cat > /etc/caddy/Caddyfile.newdomain << 'EOF'
   newdomain.com {
       tls admin@example.com
       reverse_proxy localhost:8500
       encode gzip zstd
   }
   EOF
   echo 'import /etc/caddy/Caddyfile.newdomain' >> /etc/caddy/Caddyfile
   ```

2. **Python script** (reliable for complex edits):
   ```python
   with open('/etc/caddy/Caddyfile', 'r') as f:
       content = f.read()
   marker = 'previous-block-ending-line'
   before, after = content.split(marker, 1)
   new_block = '''
   newdomain.com {
       tls admin@example.com
       reverse_proxy localhost:8500
       encode gzip zstd
   }
   '''
   content = before + marker + new_block + after
   with open('/etc/caddy/Caddyfile', 'w') as f:
       f.write(content)
   ```

3. **Full-file extraction + reconstruction** (use when recovery is needed):
   ```bash
   head -n <LINE> /etc/caddy/Caddyfile > /tmp/caddy-new
   cat >> /tmp/caddy-new << 'EOF'
   newdomain.com { ... }
   EOF
   tail -n +<LINE+1> /etc/caddy/Caddyfile >> /tmp/caddy-new
   caddy validate --config /tmp/caddy-new --adapter caddyfile
   cp /tmp/caddy-new /etc/caddy/Caddyfile
   ```

**If you must use sed** (single-line changes only):
```bash
sed -i 's/old-string/new-string/' /etc/caddy/Caddyfile
```
After ANY edit: `caddy fmt --overwrite /etc/caddy/Caddyfile && caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile` before reload.

See `references/multi-service-deployment.md` for the full workflow (inline sed, docker container file editing, PostgreSQL setup, PM2 management).

### UFW

If the service is reverse-proxied by Caddy (which handles public ports 80/443), **no new UFW rule needed**. Only add a UFW rule if the service is accessed directly on a custom port.

### Related Skills

For the full workflow from server check → install → Caddy setup, see `self-hosted-docker-deployment`.

---

## Modular Config with `import`

Split large Caddyfiles into separate site block files:

```caddy
# /etc/caddy/Caddyfile — main file
import Caddyfile.part
import Caddyfile.kbizhub

# /etc/caddy/Caddyfile.part
privseai.com { ... }

# /etc/caddy/Caddyfile.kbizhub
http://kbizhub.com:80 { ... }
```

**Pitfall:** `import` injects content inline at the import point. The imported file must contain a complete site block, not orphaned directives. If you accidentally add directives outside a site block, Caddy will error: `parsed 'X' as a site address, but it is a known directive`.

### 🔴 Critical: Verify ALL imports after refactoring

When the Caddyfile is restructured (e.g., a large single file is split into imported parts), missing imports are **silent** — Caddy validates without error but the missing site block simply stops serving. The config may validate cleanly while a domain returns 308 redirect loops (Cloudflare proxy with no origin = redirect to itself).

"525 SSL Handshake Failed".

**Same symptom for orphaned site blocks in never-imported files.** A site block that lives in a dedicated file (e.g., `/etc/caddy/Caddyfile.part` with `api.privseai.com { ... }`) but is never imported in the main Caddyfile produces the same 525. Diagnose by grepping for the domain across ALL `.part`/`.conf` files in `/etc/caddy/` and cross-referencing against active imports.

**525 → blank SPA page (indirect effect).** When a Vue/React SPA loads fine (HTTP 200, HTML served) but its API backend returns 525, the SPA renders a blank white page — no error visible. Always check the API backend's Caddy config when an SPA shows blank.

**Fix:** After any Caddyfile refactoring that touches domain blocks,
1. Check EVERY domain that used to work — not just the one you edited
2. For displaced root domains, add a new block serving the same content or a redirect
3. `caddy validate --config /etc/caddy/Caddyfile` (passes even if a domain block is missing!)
4. `caddy reload --config /etc/caddy/Caddyfile`
5. Test every domain with `curl -sI https://each-domain.com/` — not just the one you edited
6. Check for 308 redirect loops (Cloudflare proxy with no origin = redirect to itself)
7. Check that `handle_path` blocks have a preceding `redir /path /path/ 308` for the no-trailing-slash case

## Nginx → Caddy Migration

When the user says "delete nginx", switch from reverse-proxy-to-nginx to direct Caddy file serving:

**Before (nginx as intermediate):**
```caddy
http://kbizhub.com:80 {
    reverse_proxy localhost:8080 {
        header_up Host {host}
    }
}
```

**After (Caddy direct):**
```caddy
http://kbizhub.com:80 {
    redir / /payment/ 301
    handle /_astro/* {
        root * /var/www/kbizhub/public
        file_server
    }
    handle_path /payment/* {
        root * /var/www/kbizhub/public/payment
        file_server
    }
    handle { ... }
}
```

**Nginx → Caddy directive mapping:**
| Nginx | Caddy |
|-------|-------|
| `rewrite ^/$ /path/ permanent;` | `redir / /path/ 301` |
| `location /path/ { alias /dir/; }` | `handle_path /path/* { root * /dir; file_server }` |
| `location /_astro/ { alias /dir/; }` | `handle /_astro/* { root * /dir; file_server }` |
| `location / { try_files $uri =404; }` | `handle { file_server }` |
| `add_header Cache-Control "...";` | `header Cache-Control "..."` |

**Steps:**
1. Stop + disable nginx: `systemctl stop nginx && systemctl disable nginx`
2. Replace `reverse_proxy` block in Caddy with `file_server` + `handle` blocks
3. Reload Caddy: `systemctl reload caddy`
4. Test all routes with curl

## Common Pitfalls

### 🔴 File permissions cause silent 403

Files created via `write_file` or `cp` are owned by root with permissions `600` (`-rw-------`). Caddy runs as `www-data`/`caddy` and returns **403 Forbidden** for unreadable files. Fix: `chmod 644 /path/to/file`. Always verify permissions after placing new files in Caddy roots.

### 🔴 New Subdomain Site Block Gets Nested in Previous Block (Leading `\t`)

When adding a new top-level site block with `sed`, `python3`, or `ruby` to a multi-block Caddyfile, the new block can become **indented** — nested inside the previous site block — if the insertion logic targets the wrong `}`.

**Symptom:** `caddy reload` errors with:
```
Error: adapting config using caddyfile: /etc/caddy/Caddyfile:NNN: unrecognized directive: newdomain.com
```

The error message is misleading — it doesn't mean the directive `newdomain.com` is unknown. **It means Caddy is parsing the new block as a **directive inside the previous site block** because of leading tab indentation.**

**Root cause:** A new site block MUST start at column 0 (no leading whitespace). If it has even one leading tab `\tnewdomain.com {`, Caddy treats it as a directive of the enclosing site block.

| Block position | Indentation | Caddy Parses As | Result |
|---|---|---|---|
| Top-level (new site) | `newdomain.com {` (col 0) | ✅ New site block | Correct |
| Inside existing site | `\tnewdomain.com {` (indented) | ❌ Directive of parent site | `unrecognized directive` error |

**How to diagnose:**
```bash
# Check if the new block has leading whitespace
sed -n 'NNNp' /etc/caddy/Caddyfile | cat -A
# If output starts with ^I (tab) or spaces, it's nested inside the previous block
```

**Fix:** Ensure all site block headers start at column 0:
```bash
# De-indent a site block (remove leading tab) — DANGER: make sure it's the right block!
sed -i '/^[[:space:]]*newdomain\.com {/s/^[[:space:]]*//' /etc/caddy/Caddyfile
# Then add the missing closing } for the parent block
# Run fmt and reload
```

**Prevention pattern (Python, most reliable):**
```python
with open('/etc/caddy/Caddyfile', 'r') as f:
    lines = f.readlines()

# Append new block at end of file — always column 0
lines.append('\n')
lines.append('newdomain.com {\n')
for line in ['\ttls admin@example.com\n', '\troot * /var/www/path\n', '\tfile_server\n']:
    lines.append(line)
lines.append('}\n')

with open('/etc/caddy/Caddyfile', 'w') as f:
    f.writelines(lines)
```

**Alternative: Use a separate import file** (avoids nesting risk entirely):
```bash
cat > /etc/caddy/Caddyfile.newdomain << 'EOF'
newdomain.com {
    tls admin@example.com
    root * /var/www/path
    file_server
}
EOF
echo 'import /etc/caddy/Caddyfile.newdomain' >> /etc/caddy/Caddyfile
```

- **🔴 `redir` after `handle` blocks never fires**: In Caddy v2, `handle` blocks act as terminal route groups — once a request matches a `handle` block, Caddy stops evaluating further directives. If a `redir` directive is placed AFTER `handle` blocks, the catch-all or most-specific `handle` block catches `/` before the redirect ever runs. **Always place `redir / /target 302` BEFORE any `handle` blocks in the site block.** Use `redir` (not a `handle` wrapper) so it runs at the top level and terminates the request without entering a handler. This also applies to `redir /some-path /other 308` — the redirect runs before any proxying happens, which is more efficient than proxying-and-redirecting from the backend.

- **🔴 `handle` block ordering vs catch-all (404 master):** Caddy evaluates `handle` blocks **top-to-bottom** and the FIRST match wins. If a catch-all `handle { reverse_proxy ... }` block is defined **upstream** (earlier in the file) of a specific route like `handle /path/* { reverse_proxy ... }`, the catch-all catches ALL requests including those meant for the specific route, returning 404 from the wrong backend. This is the single most common Caddy misconfiguration that produces mysterious 404 errors that cannot be reproduced via direct curl to the backend. **Always place all specific `handle` / `handle_path` blocks BEFORE any catch-all `handle` block in the same site block.** Diagnostic: the page returns a 404 with server=uvicorn (or the catch-all backend's server header) instead of the expected backend. Fix: relocate the specific `handle /path/*` block above the catch-all, then `caddy reload`.

- **`file_server` subdirective support varies by Caddy version**: The `file_server` directive supports subdirectives like `precompress br gzip` only in certain builds/versions. If you get `parsing caddyfile tokens for 'file_server': unknown subdirective 'precompress'`, remove the subdirective block and use a bare `file_server`. Let Caddy's top-level `encode` directive handle compression instead:
  ```
  # ✅ WORKS: bare file_server + global encode
  encode gzip zstd
  handle_path /videos/* { root * /var/www/videos; file_server }
  # ❌ FAILS: file_server { precompress br gzip }
  ```
  The bare `file_server` still handles byte-range requests (for video streaming) automatically. Test with `caddy version` before using subdirectives.

- **WebSocket handled automatically**: Caddy v2's `reverse_proxy` auto-upgrades WebSocket connections. No special `@ws_connection` handler needed — remove any existing ones, they're redundant.
- **CSS file returns 0 bytes via HTTPS but exists on disk**: The `handle`/`handle_path` mismatch causes asset files to be looked up at the wrong path relative to root.
- **🔴 Critical: `caddy fmt --overwrite` can corrupt multi-line `header { }` blocks**: When Caddy's formatter encounters a `header {` block with multiple directives, it may strip the `header {` opening line entirely, leaving orphaned directives (e.g., `X-Frame-Options "DENY"`, `Content-Security-Policy "..."`) outside any site block. These orphaned lines are then parsed as site addresses, causing errors like:
  ```
  parsed 'encode' as a site address, but it is a known directive; directives must appear in a site block
  ```
  **Diagnosing**: The error line number keeps shifting after each fix attempt — there are multiple broken blocks. Check for `header {` lines that disappeared:
  ```bash
  # Find lines that look like header directives but sit at site-block indentation
  grep -n "\t\tX-Frame-Options\|\t\tContent-Security-Policy\|\t\tAccess-Control-Allow-Origin" /etc/caddy/Caddyfile
  ```
  **Repair**: Add back the missing `header {` line before each group of orphaned directives. Or more efficiently, use a Python script to scan and wrap:
  ```python
  header_directives = ['Strict-Transport-Security', 'X-Content-Type-Options', 'X-Frame-Options',
                       'Referrer-Policy', 'Content-Security-Policy', 'Access-Control-Allow-Origin',
                       'Accept-Ranges', 'Cache-Control']
  # Find orphaned header lines (tab-indented inside site block, not inside header block)
  # and wrap them with 'header {' + '}'
  ```
  **Prevention**: Before running `caddy fmt --overwrite`, verify that all `header { }` blocks have their opening line intact. If Caddy reports format inconsistencies but the file is already working, consider whether reformatting is worth the risk.
- **Mobile view shows different page than desktop**: Client-side SPAs (Flutter, React) intercept navigation. Use `window.location.href` for external links, not client-side routing.
- **Image 404 on deployed site**: Image `src` path must match how Caddy resolves it. If using `handle`, prefix image paths with the subdirectory (`/payment/images/foo.jpg`). If using `handle_path`, use root-relative paths (`/images/foo.jpg`).
- **308 redirect loop**: When both HTTP→HTTPS redirect and path redirects are active, ensure the HTTPS listener handles the final path correctly.
- **🔴 Config disabled as `.bak`**: A Caddyfile site block renamed to `.bak` is completely invisible to Caddy. The domain returns Cloudflare 525 (or connection refused if direct). When searching for a missing domain, check for `.bak` files in `/etc/caddy/`:
  ```bash
  ls /etc/caddy/*.bak 2>/dev/null
  grep -l "missing.domain.com" /etc/caddy/*.bak 2>/dev/null
  ```
  Restore from `.bak` and add the import if needed.

  **⚠️ `.bak` files may have syntax errors.** A common pattern: someone commented out a site block header (`# domain.com {`) but left the internal directives uncommented. When the `.bak` file is `import`-ed into the active config, the orphaned directives (e.g., `handle /path/* { ... }`) sit outside any site block, causing:
  ```bash
  Error: parsed 'handle' as a site address, but it is a known directive; directives must appear in a site block
  ```
  ### 🔴 Importing a file that duplicates an existing site block causes `ambiguous site definition`

  If the main Caddyfile already has a `muhantube.com { }` block, importing a Caddyfile.muhantube that also starts with `muhantube.com { }` produces:
    ```bash
    Error: adapting config using caddyfile: ambiguous site definition: muhantube.com
    ```
    **Fix:** Do NOT import the file as a whole. Instead, extract only the subdomain block(s) that aren't in the main file (e.g., just `puter.muhantube.com { ... }`) and add them directly to the main Caddyfile. Use `sed -i` to insert the new block at the right position, then `caddy fmt --overwrite && caddy reload`.

  ### 🔴 Same hostname across imports MERGES routes (does NOT error)

  When two imported Caddyfiles both define a site block for the **same hostname**, Caddy's behavior depends on the listener context:

  | Scenario | Behavior |
  |----------|----------|
  | Same port/listener (typical) | **Routes are merged** — both blocks' handlers combine. No error. |
  | Different ports/listeners | **`ambiguous site definition`** error |

  **Pitfall:** If you write a new Caddyfile.xxx that defines `domain.com { ... }` expecting it to **replace** an existing `domain.com { ... }` from another import, the routes from BOTH files apply. The new file's handlers append to, not override, the existing handlers. This caused a real debugging session where a simple `root * /var/www/kbizhub; file_server` block was combined with `/menu/_shared/*` and `/usdt*` routes from another config, producing unexpected behavior.

  **Diagnose with adapted JSON:**
  ```bash
  caddy adapt --config /etc/caddy/Caddyfile 2>/dev/null | python3 -c "
  import sys, json
  config = json.load(sys.stdin)
  for app in config.get('apps',{}).get('http',{}).get('servers',{}).values():
      for route in app.get('routes',[]):
          for match in route.get('match',[]):
              if 'host' in match:
                  for host in match['host']:
                      if 'target-domain' in host:
                          r = json.dumps(route, indent=2)
                          print(f'{host}: {len(r)} chars')
                          # Count sub-routes
                          for h in route.get('handle',[]):
                              if h.get('handler') == 'subroute':
                                  print(f'  {len(h.get(\"routes\",[]))} sub-routes')
  "
  ```

  **Prevention:** Before adding a new site block for a domain, grep all imported files:
  ```bash
  grep -rn "^$DOMAIN {" /etc/caddy/Caddyfile /etc/caddy/Caddyfile.* 2>/dev/null | grep -v .bak
  ```

  If another file already defines the same host, either:
  - Modify the existing block instead of adding a new one
  - Or remove the domain from the older import before adding the new one
  - Or use a different subdomain/port to avoid overlap

## PHP-FPM Integration (php_fastcgi)

When serving a PHP application (upload panel, admin dashboard, etc.) alongside static files from the same Caddy domain.

### Pattern

```caddy
handle_path /upload* {
    root * /var/www/html/upload
    php_fastcgi unix//var/run/php/php8.3-fpm.sock
    file_server
}
```

- `php_fastcgi` handles `.php` files — passes them to PHP-FPM for processing
- `file_server` handles static files (`.html`, `.css`, `.js`, images)
- Both directives in the same block: if the request matches a `.php` file → PHP-FPM, otherwise → file_server
- The PHP-FPM socket path must match your installed version (`php8.3`, `php8.2`, etc.)

### Socket Path Discovery

```bash
# Find the PHP-FPM socket
ls /var/run/php/*.sock
# or
find /run -name "php*.sock" 2>/dev/null
```

### Pitfalls

- **WordPress mu-plugin permission pitfall:** When creating `mu-plugins/` files via write_file, files get `root:root` ownership with `600` permissions. WordPress runs as `www-data` and silently skips unreadable mu-plugins (`include_once(...): Failed to open stream: Permission denied`). After creating mu-plugins, ALWAYS:
  ```bash
  chown www-data:www-data wp-content/mu-plugins/*.php
  chmod 644 wp-content/mu-plugins/*.php
  ```
  Check `wp-content/debug.log` for `Permission denied` errors if CSS/functionality isn't loading.
- **Socket path typo:** `unix//var/run` (double slash) vs `unix:/var/run` (single slash). Caddy uses `unix//var/run/...` (double slash after `unix:` — the correct format is `unix//path`, where the second `/` starts the absolute path).
- **PHP-FPM must be running:** `systemctl status php*-fpm` before reloading Caddy. If PHP-FPM is stopped, Caddy returns 502 Bad Gateway for `.php` URLs.
- **File permissions:** The PHP-FPM pool's `www.conf` `user` and `group` must have read access to the root directory. Default `www-data` usually works for `/var/www/`.
- **Upload directory must exist:** The PHP code writes to a destination path. Create it with `mkdir -p` before testing.
- **500MB+ uploads:** PHP's default `upload_max_filesize` (2M) and `post_max_size` (8M) block large files. Set in `/etc/php/*/fpm/php.ini`: `upload_max_filesize = 500M`, `post_max_size = 500M`, `max_execution_time = 300`, then `systemctl restart php*-fpm`.
- **Caddy timeout for long uploads:** If the upload takes >30s, Caddy may timeout before PHP finishes. Add a `reverse_proxy` transport timeout or increase the PHP `max_execution_time`.
- **Caddy reload after PHP changes:** Adding `php_fastcgi` to a Caddy block requires a `systemctl reload caddy` — just like any other Caddyfile change.
- **`handle_path` + PHP = both in same block:** Both `php_fastcgi` and `file_server` go inside the same `handle_path` block. Caddy routes `.php` to PHP-FPM and everything else to file_server.

---

## Diagnosing Listen / Bind Issues

When Caddy seems to be listening on a port but connections are refused, the cause may be subtle IPv6-only binding or MPTCP interference.

### Quick Check: Is Port Really Accepting Connections?

```bash
# Python socket test — checks TCP handshake, not just socket existence
python3 -c "
import socket
for family, addr, label in [
    (socket.AF_INET, '127.0.0.1', 'IPv4'),
    (socket.AF_INET6, '::1', 'IPv6'),
]:
    s = socket.socket(family, socket.SOCK_STREAM)
    s.settimeout(2)
    try:
        s.connect((addr, 80))
        s.send(b'GET / HTTP/1.0\r\nHost: your-domain.com\r\n\r\n')
        data = s.recv(4096)
        print(f'{label}:80 — CONNECTED: {data[:100]}')
    except Exception as e:
        print(f'{label}:80 — {e}')
    s.close()
"
```

| Result | Meaning |
|--------|---------|
| IPv6 connects, IPv4 `Connection refused` | Socket bound to IPv6 only (`[::]:port`), and `net.ipv6.bindv6only=0` isn't working (likely MPTCP interference) |
| Both connect | Normal dual-stack |
| Both `Connection refused` | No listener on that port at all; check Caddy config |

### Inspect Actual Socket Binding

`ss` output can be misleading — it shows `*:port` for both pure-IPv6 and dual-stack sockets. Check the kernel directly:

```bash
# Check the LISTEN socket — only shows port 80 in IPv6 if it's IPv6-only
cat /proc/net/tcp6 | grep ":0050" | grep -E "^\\s+[0-9]+:"
# Or check ALL listen sockets with their address families
cat /proc/net/tcp 2>/dev/null | awk '$4 == "0A" {print}'  # IPv4 LISTEN
cat /proc/net/tcp6 2>/dev/null | awk '$4 == "0A" {print}'  # IPv6 LISTEN

# Check socket details including MPTCP status
ss -tlnpi '( sport = 80 )'
# Look for 'tcp-ulp-mptcp' — if present, MPTCP is active on this socket
```

**Pattern — `ss` shows `*:80` but `/proc/net/tcp6` is the only entry:** Caddy's automatic HTTP->HTTPS redirect server creates an IPv6-only socket (`[::]:80`). With `sysctl net.ipv6.bindv6only = 0` (default), Caddy expects IPv4-mapped IPv6 to work. However, **MPTCP (Multipath TCP) sockets with `tcp-ulp-mptcp` can break IPv4-mapped IPv6 acceptance** on kernels 6.8.x, causing IPv4 port 80 to return `Connection refused` while IPv6 works perfectly.

**Impact:** Cloudflare in "Flexible" SSL mode connects on port 80 via IPv4 → connection refused → 521. Cloudflare in "Full" mode connects on port 443 (which is a separate IPv4+IPv6 socket) → works fine. Other CDNs or direct IPv4 visitors to port 80 also fail.

### Caddy Admin API — Inspect Live Server Config

The admin endpoint (`localhost:2019`) shows what Caddy *thinks* it's doing, independent of kernel socket state:

```bash
# List all HTTP servers and their listen addresses
curl -s http://127.0.0.1:2019/config/apps/http/servers/ | python3 -c "
import json,sys
d = json.load(sys.stdin)
for name, srv in d.items():
    print(f'{name}:')
    print(f'  Listen: {srv.get(\"listen\", \"N/A\")}')
    auto = srv.get('automatic_https', 'default')
    print(f'  AutoHTTPS: {auto}')
    routes = srv.get('routes', [])
    for r in routes[:5]:
        match = r.get('match', [{}])
        if match and 'host' in match[0]:
            print(f'  -> {match[0][\"host\"]}')
    print()
"

# List all TLS-automated domains
curl -s http://127.0.0.1:2019/config/apps/http/servers/srv0/ 2>/dev/null | python3 -c "
import json,sys; d=json.load(sys.stdin)
r = d.get('routes',[])
for route in r:
    for m in route.get('match',[]):
        print(m.get('host',['?'])[0])
" 2>/dev/null
```

This is especially useful when port 80 shows as listening in `ss` but doesn't answer — the admin API reveals the actual configured listener addresses.

### Checking Caddy's Certificate Store

```bash
# Find cert storage location
ls /var/lib/caddy/.local/share/caddy/certificates/acme-v02.api.letsencrypt.org-directory/ 2>/dev/null \
  || ls /root/.local/share/caddy/certificates/acme-v02.api.letsencrypt.org-directory/ 2>/dev/null

# Check if a specific domain has a cert
ls /var/lib/caddy/.local/share/caddy/certificates/acme-v02.api.letsencrypt.org-directory/ | grep -i "domain.com"

# Also check local (self-signed/internal) certs
ls /var/lib/caddy/.local/share/caddy/certificates/local/ 2>/dev/null | grep -i "domain.com"
```

**Common scenario:** A domain has a valid Let's Encrypt cert (listed in acme dir) but still gets Cloudflare 521. This usually means the origin port is unreachable (port 80 IPv4 issue) or Cloudflare SSL mode doesn't match (Flexible vs Full).

### Fixing IPv4 Port 80 Issues

**Option A — Use socat as an IPv4-to-IPv6 bridge:**
```bash
# Redirect IPv4 port 80 to Caddy's IPv6 port 80
socat TCP4-LISTEN:80,reuseaddr,fork TCP6:[::1]:80
```
⚠️ Only works if Caddy doesn't already have `*:80` bound (which blocks IPv4 bind). If Caddy has IPv6-only port 80 (`[::]:80`), this should work — but on kernels with MPTCP issues, Caddy's socket may still block the IPv4 bind.

**Option B — Rely on port 443 only (change Cloudflare SSL mode):**
Since Caddy's port 443 listener works on both IPv4 and IPv6, configure Cloudflare to **Full** or **Full (strict)** SSL mode — Cloudflare connects to origin on port 443 instead of port 80.

**Option C — Use `tls internal` on a Cloudflare-proxied domain and set Cloudflare to Full (strict):**
```caddy
domain.com {
    tls internal
    root * /var/www/path
    file_server
}
```
This generates a self-signed cert for the origin-server connection. Cloudflare in Full (strict) mode trusts self-signed certs and connects on port 443. The visitor gets Cloudflare's valid edge cert.

## Reload Commands

```bash
# Format config (fix indentation — must run before reload if you edited with sed)
caddy fmt --overwrite /etc/caddy/Caddyfile

# Systemd
systemctl reload caddy

# Manual (no systemd)
caddy reload --config /etc/caddy/Caddyfile

# Check config syntax without applying
caddy validate --config /etc/caddy/Caddyfile
```

**⚠️ Always format before reload** when editing the Caddyfile with `sed` (or any tool that doesn't preserve tab indentation). Caddy is lenient about indentation on reload but strict on startup — an unformatted file may fail on next restart while passing reload.
```

## Reverse Proxy Host Header Override

Some applications (Puter, dev-mode Node.js apps, subdomain-routing frameworks) inspect the `Host` header to determine their internal routing. When proxied behind Caddy on a different domain, they may redirect to wrong URLs or return 404s on API calls.

### Pattern

```caddyfile
app.yourdomain.com {
    reverse_proxy localhost:4100 {
        header_up Host app.localhost    # ⚠️ Override to app's expected Host
    }
}
```

### When to Use

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| App redirects to `site.app.localhost/` | App expects `app.localhost` Host header | Override Host with app's dev domain |
| API endpoints return 404 | Subdomain-based API routing failing | Same fix |
| WebSocket connections fail | Host mismatch in upgrade headers | Same fix (WS uses the same Host override) |

### Pitfalls

- **Host header is also used for HTTP redirects** — the override affects `Location` headers the app generates. The browser follows the redirect using the overridden Host, which may not resolve. Ensure the final redirect target resolves to the Caddy server.
- **`header_up` overrides the outgoing header only** — the incoming request's original Host is still visible to Caddy's own routing. The override only affects what the backend receives.
- **Check what the app actually expects** — Look at startup logs for `"Puter is now live at: https://puter.localhost:4100"` or similar. That's the Host it expects.
- **This is NOT the same as `reverse_proxy` with `Host {host}`** — the `header_up Host {host}` directive preserves the original client Host, while `header_up Host fixed-host` overrides it unconditionally.

When proxying to upstream services that may take a long time to respond (e.g., LLM API calls, long-running scripts, large file uploads), Caddy's default timeouts can kill the connection before the upstream finishes.

### Default Timeouts

| Timeout | Caddy Default | Behavior |
|---------|--------------|----------|
| `read_timeout` | None (inherits HTTP server's) | Time to read upstream response headers |
| `write_timeout` | None (inherits HTTP server's) | Time to write upstream request body |
| `dial_timeout` | 30s | Time to connect to upstream |
| `next_hop_timeout` | 600s | Per-hop timeout |

### Configuration

```caddyfile
# For an API endpoint that calls LLM models (may take 5+ minutes)
handle /api/long-running/* {
    reverse_proxy localhost:PORT {
        transport http {
            read_timeout 600s      # 10 minutes to read upstream response
            write_timeout 600s     # 10 minutes to write upstream
            dial_timeout 30s       # Keep default for connection
        }
    }
}
```

### When to Apply

| Backend Type | Recommended Timeout | Reason |
|-------------|--------------------|--------|
| FastAPI/uvicorn (normal API) | Default (none) | Fast responses |
| LLM proxy endpoints | 300-600s | Model inference can take minutes |
| Python subprocess calling AI CLIs | 600s | subprocess.run calls to `oc`/`claw`/`openclaude` |
| File upload | 300s | Large files need more time |
| WebSocket | None (disable) | Streaming connections |

### Interaction with Upstream Timeouts

The Caddy timeout must be **larger than or equal to** the upstream server's timeout. If your Python HTTP server uses `subprocess.run(..., timeout=600)` but Caddy's `write_timeout` is 120s, the Caddy-side timeout triggers first.

```python
# Python HTTP server — subprocess timeout must be ≤ Caddy timeout
result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
```

### Pitfalls

- **Caddy timeout returns 502 Bad Gateway** — If Caddy's upstream read timeout fires before the backend responds, the browser gets a 502 instead of the actual response.
- **Test with a blocking endpoint first** — Create a simple `/sleep` endpoint that waits N seconds to verify the timeout chain works.
- **`transport http` block wraps ALL reverse_proxy options for that connection** — if you add `health_uri` or other transport-level settings, they go inside the same block.
- **Timeouts apply per-hop** — If Caddy proxies to another proxy (chain of 2), each hop has its own timeout budget.
- **Cloudflare may also timeout** — Cloudflare's default timeout for origin connections is 100s. For very long requests (>100s), you may need Enterprise Cloudflare or use a polling/streaming pattern instead.

## S3 / MinIO / RustFS Media Proxying

When media files (videos, images) are stored in an S3-compatible object store (MinIO, RustFS, etc.) but need to be served from the same domain as the main application:

## Allowing Iframe Embedding (X-Frame-Options Removal)

When you want to embed a third-party web app inside an iframe (e.g., embedding PixelFed, OwnCast, or other proxied services into a unified dashboard/hub page), the upstream service may set `X-Frame-Options: DENY` or `X-Frame-Options: SAMEORIGIN` headers that prevent cross-origin iframe embedding.

### Pattern: Remove X-Frame-Options from Upstream Responses

```caddy
pics.privseai.com {
    reverse_proxy localhost:8088

    # Remove X-Frame-Options so this service can be embedded in iframes
    header -X-Frame-Options

    # Optional: allow other CORS headers for the embedding page
    header {
        Access-Control-Allow-Origin "*"
    }
}
```

**Caveats:**
- `header -X-Frame-Options` removes the header from ALL responses (main page, API, assets). This reduces clickjacking protection — only use when you control both the embedding page and the embedded service.
- If both services are on the **same origin** (e.g., `app.privseai.com/unified/` embeds `pics.privseai.com`), they are different domains — `SameOrigin` check would block unless the header is removed.
- For embedding under the **same domain** (e.g., both served from `app.privseai.com/` with path-based routing), no X-Frame-Options removal is needed since SameOrigin allows it.
- CSP `frame-ancestors` may also block embedding: add `header -Content-Security-Policy` if CSP restricts framing.

### Creating a Unified Hub Page

When you can't modify the compiled Flutter/SPA app (no SDK available), create a lightweight HTML hub page that iframes the services:

```html
<html>
<head>
<style>
  /* Tab navigation bar */
  .tabs { display: flex; background: #1a1a3e; }
  .tab { flex: 1; padding: 12px; text-align: center; cursor: pointer; ... }
  .tab.active { color: #f02c56; border-bottom: 2.5px solid #f02c56; }
  /* Iframe container */
  .content iframe { position: absolute; width: 100%; height: 100%; border: none; }
  .content iframe:not(.active) { opacity: 0; pointer-events: none; }
</style>
</head>
<body>
  <div class="tabs">
    <button class="tab active" onclick="switchTab('feed')">Feed</button>
    <button class="tab" onclick="switchTab('live')">Live</button>
    <button class="tab" onclick="switchTab('premium')">Premium</button>
  </div>
  <div class="content">
    <iframe id="feed-frame" class="active" src="https://pics.privseai.com"></iframe>
    <iframe id="live-frame" src="https://live.privseai.com"></iframe>
    <iframe id="premium-frame" src="https://fan.privseai.com"></iframe>
  </div>
</body>
</html>
```

**Deploy:** Serve from Caddy as static files:
```caddy
# Add to the main app's Caddy site block
handle_path /unified/* {
    root * /var/www/privseai/unified
    file_server
}
```

### Check if a Service Can Be Embedded

```bash
# Check for X-Frame-Options header
curl -sI https://target-service.com/ | grep -i "frame-options"

# Check for CSP frame-ancestors
curl -sI https://target-service.com/ | grep -i "content-security-policy" | grep -i "frame-ancestors"
```

If either returns a value, remove via Caddy `header -X-Frame-Options` and/or `header -Content-Security-Policy`.

### References

- `references/caddy-api-path-bridging.md` — API path matching via Caddy prefix stripping + backend adapter controller (NestJS example)

### Pattern

```caddy
domain.com {
  # Proxy S3 bucket files through Caddy (same origin = CSP-safe)
  handle_path /s3/bucket-name/* {
    rewrite * /bucket-name{path}
    reverse_proxy http://127.0.0.1:9000    # S3 endpoint
  }

  # Then existing reverse proxy or file_server
  handle {
    reverse_proxy http://127.0.0.1:3000
  }
}
```

Then reference files as `/s3/bucket-name/app/public/videos/video123.mp4` — same-origin, no CORS issues, no CSP violations.

### When to Use

| Scenario | Why |
|----------|-----|
| CSP doesn't allow external media hosts | `media-src 'self'` — must serve from same domain |
| Video thumbnails for a gallery page | Thumbnails served alongside the HTML, same origin |
| User uploads stored in S3 | Avoid exposing raw S3 endpoint or dealing with CORS |
| RustFS/MinIO local to server | No public S3 endpoint needed — just proxy through Caddy |

### Configuration with Authentication

If the S3 bucket requires authentication, Caddy's reverse proxy passes through the request without one (for public/readable buckets). For private buckets, either:
1. Set the bucket to public-read for thumbnails
2. Use Caddy's `header_up` to inject auth headers:
   ```caddy
   handle_path /s3/* {
     rewrite * /{path}
     reverse_proxy http://127.0.0.1:9000 {
       header_up Authorization "Bearer YOUR_S3_KEY"
     }
   }
   ```

### Pitfalls

- **Bucket path prefix**: S3-compatible stores (RustFS, MinIO) use path-style URLs like `/bucket-name/key`. The `rewrite` directive in the Caddy config strips the `/s3/` prefix and prepends the bucket name to form the correct S3 key path.
- **Cache headers**: Add `header` directives for immutable content (thumbnails): `header Cache-Control "public, max-age=86400"`
- **CORS is bypassed**: Since the files are served from the same origin, the browser never sends CORS preflight requests — no CORS configuration needed on the S3 side.

## UI Injection via Static File Interception

Inject custom UI elements (nav bars, banners, widgets) into third-party web applications served behind Caddy reverse proxy.

### Pattern

Place static file handlers BEFORE the reverse proxy handler so Caddy intercepts requests for your custom assets:

```caddy
example.com {
    # 1. Custom CSS/JS (intercepted before the app gets the request)
    handle /custom-nav.css {
        root * /var/www/custom
        file_server
    }
    handle /custom-nav.js {
        root * /var/www/custom
        file_server
    }

    # 2. Custom pages served alongside the app
    redir /videos /videos/ 308
    handle_path /videos/* {
        root * /var/www/custom/videos
        file_server
    }

    # 3. Then the app's reverse proxy
    handle {
        reverse_proxy http://127.0.0.1:3000
    }
}
```

### Integrating with the Target App

**Pattern A — Template override (Docker volume mount):**
1. Extract the target app's layout template from the Docker image: `docker run --rm <image> cat /path/to/layout.html.haml > custom_layout.html.haml`
2. Modify to add `<link>` and `<script>` tags referencing your custom assets
3. Mount the modified template: `./custom/layout.html.haml:/app/path/to/layout.html.haml`
4. Recreate the container: `docker compose up -d --force-recreate <service>`
5. The app now serves your custom CSS/JS from the same origin, passing all CSP checks

**Pattern B — Caddy-only (no app modification):**\
For apps that don't support template overrides, serve a standalone HTML page from Caddy that embeds or wraps the app. Use the `handle` + `file_server` pattern above.

**Pattern C — Direct container file editing:**\
When the app's public directory is writable inside the Docker container (e.g., Mastodon's `/opt/mastodon/public/`), edit files directly rather than intercepting at the Caddy level.

```bash
# Copy new file to container temp dir
docker cp /tmp/new-file.js container-name:/tmp/

# Overwrite as root, then fix ownership
docker exec -u 0 container-name sh -c "
  cat /tmp/new-file.js > /opt/app/public/target.js
  chown appuser:appuser /opt/app/public/target.js
"
```

**When to use:** The JS/CSS file already exists inside the container and is served by the app. Rather than adding a Caddy handle block to intercept it (which requires Caddyfile edit + reload), just edit the file in-place inside the container. Changes take effect immediately on next browser load.

**Why `docker cp` → `cat >` instead of `docker cp` directly?** Overwriting a file actively mapped by the container's web server process causes `unlinkat: device or resource busy`. The `cat >` pipe overwrites file contents in-place without replacing the inode, avoiding this error.

**Why `-u 0`?** Files owned by `root` inside the container need root privilege to overwrite, even if the container process runs as non-root. After overwriting, restore ownership to the container's runtime user.

**See also:** `references/multi-service-deployment.md` for the full workflow with Docker container file editing.

### CSP Considerations

When injecting assets into a third-party app, Content Security Policy headers may block your scripts or styles:

```
# Typical production CSP:
script-src: 'self' https://example.com
style-src: 'self' https://example.com 'nonce-...'
```

- ✅ **External CSS/JS from same origin** are allowed (`'self'` includes both the app and Caddy-served assets on the same domain)
- ❌ **Inline scripts** without nonce are blocked; load via `<script src="/file.js">` instead
- ❌ **Inline styles** without nonce are blocked; load via `<link rel="stylesheet" href="/file.css">` instead
- ✅ **Inline styles created by a loaded JS file** (`element.style.prop = 'value'`) are fine — the script is trusted
- ⚠️ **`<style>` elements created by JS** may be blocked by `style-src` if the CSP doesn't include `'unsafe-inline'` or the nonce

### Example — DADA Nav Bar on Mastodon

Files:
- `/var/www/dada-nav/dada-nav.css` — nav bar styles
- `/var/www/dada-nav/dada-nav.js` — JS that creates the nav element and injects into `<body>`
- `/var/www/dada-nav/videos/index.html` — standalone video gallery page

Caddy config (file_server handles BEFORE reverse_proxy):
```caddy
privseai.com {
    handle /dada-nav.css { root * /var/www/dada-nav; file_server }
    handle /dada-nav.js { root * /var/www/dada-nav; file_server }
    redir /videos /videos/ 308
    handle_path /videos/* { root * /var/www/dada-nav/videos; file_server }
    handle { reverse_proxy http://127.0.0.1:3000 }
}
```

Mastodon layout override (Haml, mounted via Docker volume):
```haml
-# ── DADA Navigation ──
%link{ rel: 'stylesheet', href: '/dada-nav.css' }/
%script{ src: '/dada-nav.js', defer: true }
```

### When to Use

| Scenario | Approach |
|----------|----------|
| Add a top nav bar to an existing SaaS/dashboard | Pattern A (template override) or Pattern B (standalone page) |
| Embed custom pages alongside a web app | Pattern B (Caddy handle blocks before the proxy) |
| Serve external media (S3 thumbnails) same-origin | Pattern B + S3 proxy handle block |
| Need to modify CSP-disallowed assets | Serve everything from the same domain (Caddy file_server) |

## See Also

- `references/multi-service-deployment.md` — Real-world multi-service deployment workflow: inline sed editing, Docker file editing, PostgreSQL setup, PM2 management, verification patterns
- `references/caddy-path-matching.md` — Detailed examples and error scenarios
- `references/caddy-astro-subpath-example.md` — Full working Caddy config for serving Astro-built sites under sub-paths
- `references/caddy-flutter-astro-coexistence.md` — Flutter SPA + Astro coexistence patterns
- `references/caddy-api-path-bridging.md` — API path matching via Caddy prefix stripping + backend adapter controller (NestJS example)
- `references/iframe-subpath-proxy-patterns.md` — Iframe `<base href>` + Caddy `handle_path` conflict: when the iframe's base tag changes relative URL resolution away from Caddy's expected path
- `references/caddy-tls-cloudflare-debug.md` — Full debug workflow for TLS errors behind Cloudflare: DNS checking, certificate mismatch detection, Caddy site block audit, root-domain-missing-after-refactoring recovery
- `references/identifying-active-backend.md` — How to identify which backend (Docker, PHP-FPM, static files) is serving a domain when multiple implementations exist on the same server.
- `references/php-standalone-storefront.md` — Lightweight PHP + SQLite storefront deployment pattern as an alternative to Docker WordPress: architecture, when to use, Caddy config, and pitfalls.

## CDN Headers for Video / Media Platforms

When Caddy acts as the edge CDN for a video platform (Loops, own streaming service, etc.) behind Cloudflare, configure headers for optimal P2P CDN performance, caching, and security.

### Complete Video CDN Pattern

```caddy
video.example.com {

    tls admin@example.com

    # ── CORS (P2P CDN / SwarmCloud) ──
    # P2P CDN clients (Service Workers) need CORS to fetch segments from peers
    header Access-Control-Allow-Origin "*"
    header Access-Control-Allow-Methods "GET, HEAD, OPTIONS"
    header Access-Control-Max-Age "86400"

    # ── Service Worker ──
    # sw.js MUST have NO-cache / must-revalidate so browser always checks for updates.
    # NEVER cache a service worker for a long time — browser won't update it.
    handle /sw.js {
        reverse_proxy localhost:225
        header Cache-Control "public, max-age=0, must-revalidate"
    }

    # ── Hashed build assets (immutable cache) ──
    # Versioned JS/CSS bundles → cache forever in browser + Cloudflare
    # 🔴 CRITICAL: Use `handle` (NOT `handle_path`) when proxying to a backend!
    # `handle_path` strips the matched prefix — the backend receives `/app-C_a_hpya.js`
    # instead of `/build/assets/app-C_a_hpya.js`, causing nginx fallback → PHP → HTML.
    # `handle` preserves the full path so the backend can serve the static file.
    # Only use `handle_path` with `file_server` (where root already includes the subdir).
    handle /build/assets/* {
        reverse_proxy localhost:225
        header Cache-Control "public, max-age=31536000, immutable"
    }

    # ── Uploaded media (storage) ──
    handle /storage/* {
        reverse_proxy localhost:225
        header Cache-Control "public, max-age=31536000, immutable"
    }

    # ── Video streaming byte-range support ──
    # Required for Safari / native video players; ? conditional means "set only if
    # upstream didn't already set it"
    header ?Accept-Ranges bytes

    # ── Main app proxy ──
    reverse_proxy localhost:225

    # ── Compression ──
    encode gzip zstd

    # ── Security headers ──
    # Set at Caddy edge so nginx (if present) doesn't need to
    header X-Content-Type-Options "nosniff"
    header X-Frame-Options "SAMEORIGIN"
    header Referrer-Policy "strict-origin-when-cross-origin"
}
```

### Service Worker Cache Policy

| Path | Cache-Control | Rationale |
|------|--------------|-----------|
| `/sw.js` | `max-age=0, must-revalidate` | Browsers check for SW updates on every page load; long TTL prevents updates |
| `/build/assets/*` | `max-age=31536000, immutable` | Hashed filenames — content never changes at the same URL |
| `/storage/*` | `max-age=31536000, immutable` | Uploaded media — content is permanent once written |

**🔴 Critical:** Service Workers with `max-age=31536000` (long cache) will NOT be updated by the browser until the cache expires. Always use `max-age=0` or `no-cache` for `/sw.js`. Large-file uploads or video segments served by the SW should not also be SW-intercepted — the SW itself must be fresh.

### Configuration Verification

```bash
# Bypass Cloudflare to verify origin headers
curl -sk --resolve video.example.com:443:127.0.0.1 https://video.example.com/sw.js -I \
  | grep -iE "cache-control|http/"

# Check for duplicate headers
curl -sk --resolve video.example.com:443:127.0.0.1 https://video.example.com/ -I \
  | grep -iE "cache-control|x-frame|x-content|referrer" | sort

# Count occurrences — each should appear exactly once
curl -sk --resolve video.example.com:443:127.0.0.1 https://video.example.com/ -I \
  | grep -ci "cache-control"
```

## nginx Header Conflict Resolution (Caddy → nginx)

When Caddy reverse-proxies to a Dockerized app that uses nginx internally (Laravel, Loops, Mastodon, etc.), nginx often sets its own `add_header` directives for:
- `Cache-Control` (in `performance.conf` or `server-opts.d/performance.conf`)
- `X-Frame-Options`, `X-Content-Type-Options`, `Strict-Transport-Security`, `Referrer-Policy` (in `security.conf`)

This creates **duplicate response headers** because:
1. nginx adds the header with `add_header`
2. Caddy's `header` directive adds the same header again
3. The browser receives both, which can cause errors (CORS origin mismatch) or just waste bytes

### Fix: Remove Conflicting `add_header` from nginx

**Step 1:** Find the nginx config files inside the container:

```bash
docker exec container-name sh -c "find /etc/nginx -name '*.conf' -exec echo '=== {} ===' \; -exec cat {} \;" | grep -A2 -B2 "add_header"
```

**Step 2:** Remove the specific directives that conflict with Caddy:

```bash
docker exec container-name sh -c "
# Backup first
cp /etc/nginx/server-opts.d/performance.conf /etc/nginx/server-opts.d/performance.conf.bak
cp /etc/nginx/server-opts.d/security.conf /etc/nginx/server-opts.d/security.conf.bak

# Remove Cache-Control from nginx (let Caddy control it)
sed -i '/add_header Cache-Control/d' /etc/nginx/server-opts.d/performance.conf

# Remove security headers from nginx (Caddy sets them at edge)
sed -i '/add_header X-Frame-Options/d' /etc/nginx/server-opts.d/security.conf
sed -i '/add_header X-Content-Type-Options/d' /etc/nginx/server-opts.d/security.conf
sed -i '/add_header Referrer-Policy/d' /etc/nginx/server-opts.d/security.conf
sed -i '/add_header Strict-Transport-Security/d' /etc/nginx/server-opts.d/security.conf

# Reload nginx
nginx -s reload
"
```

**Step 3:** Verify:

```bash
curl -sk --resolve video.example.com:443:127.0.0.1 https://video.example.com/ -I \
  | grep -iE "cache-control|x-frame|x-content|referrer"
# Each header should appear exactly once
```

### 🔴 Pitfall: Container Rebuild Resets nginx Config

Changes made to nginx config files inside a running container are **ephemeral** — they are lost when the container is recreated (`docker compose up -d --force-recreate`, `docker compose down && up`, image rebuild).

**For permanent fixes**, modify the Dockerfile or mounted config volume:

```bash
# Option A: Dockerfile — edit the config file in the Dockerfile
RUN sed -i '/add_header Cache-Control/d' /etc/nginx/server-opts.d/performance.conf

# Option B: Volume mount — put the clean config files on the host and mount
# ./nginx-config/performance.conf:/etc/nginx/server-opts.d/performance.conf:ro
```

**After any rebuild:** Re-verify headers — the nginx config resets to defaults.

### When to Use This Pattern

| nginx serves | Caddy controls | Action |
|-------------|---------------|--------|
| `Cache-Control` | `header Cache-Control` | Remove from nginx |
| `Access-Control-Allow-Origin` | `header_down` | Use `header_down` inside Caddy's `reverse_proxy` block |
| Security headers | `header X-Frame-Options` etc. | Remove from nginx (or use `header_down`) |

**Alternative: Pure Caddy fix without touching nginx:** Use `header_down` inside the `reverse_proxy` block to strip upstream headers, then set your own:

```caddy
reverse_proxy localhost:225 {
    header_down -Cache-Control             # Remove nginx's Cache-Control
    header_down -X-Frame-Options           # Remove nginx's security headers
    header_down -X-Content-Type-Options
    header_down -Referrer-Policy
}
```

This approach works without modifying nginx config, but adds overhead of explicit removal. The nginx modification approach is cleaner when you control the container.

See `references/caddy-cdn-video.md` for the full loops.privseai.com implementation example.

## Proxying to Fediverse / SPA Apps (Mastodon, etc.)

When proxying to a SPA-based application (Mastodon, Pleroma, etc.) where you want the root URL to show a specific internal page (public timeline, not login):

### Catch-All `/*` Required for User Profile URLs

When proxying a root-domain Mastodon that hosts user profiles at `/@username` paths, the path matcher MUST include `/*` as a final catch-all. Without it, profile URLs fall through all handlers and return empty 200 or 404:

```caddy
@mastodon_web path /api/* /auth/* /settings/* /explore/* /public/* /about/* /terms/* /privacy/* /tags/* /embed/* /media_proxy/* /avatars/* /headers/* /emoji/* /assets/* /packs/* /system/* / /web/* /oauth/* /*
handle @mastodon_web {
    reverse_proxy http://127.0.0.1:3000
}
```

The `/*` at the end of the `path` group matches anything not caught by earlier specific paths — including `/@username`, `/users/123`, `/search`, etc. This is Mastodon's internal URL routing.

### 🔴 Pitfall: New Static Subpath Returns Mastodon 404 ("찾으려는 페이지가 존재하지 않습니다")

**This is the single most common Caddy issue on privseai.com.** When you add a new `handle_path /xxx*` block for a static directory, the new page returns Mastodon's 404 page because the catch-all `handle { reverse_proxy }` block catches the request before the static handler runs.

**Solution:** The new static handler MUST be placed BEFORE the catch-all block. Insert it alongside other static handlers at the TOP of the site block:

```caddy
privseai.com {
    # ⬆️ ALL static handles FIRST (before Mastodon)
    handle /dada-nav.css { ... }
    handle /dada-nav.js  { ... }
    handle_path /menu*   { ... }
    handle_path /upload* { ... }  # ← new static path goes here

    # ⬇️ THEN Mastodon catch-all
    @mastodon_web path ...
    handle @mastodon_web { reverse_proxy ... }

    # ⬇️ THEN other apps/reverse proxies
    handle /ai/* { reverse_proxy localhost:8000 }
}
```

**Diagnostic:** If a new page at `privseai.com/xxx/` returns "찾으려는 페이지가 존재하지 않습니다" (Mastodon 404), this is ALWAYS the cause — the request matched the `/*` catch-all before reaching the static file handler. Fix by moving the `handle_path /xxx*` block above the catch-all.

### Static Routes Must Precede Mastodon Catch-All

If custom static files (nav CSS/JS, menu pages, etc.) are served from the same domain, their `handle` blocks MUST come BEFORE the `@mastodon_web` catch-all group:

```caddy
privseai.com {
    # 0. STATIC FILES FIRST (before Mastodon catch-all)
    handle /dada-nav.css { root * /var/www/dada-nav; file_server }
    handle /dada-nav.js  { root * /var/www/dada-nav; file_server }
    handle_path /menu*   { root * /var/www/privseai/menu; file_server }

    # 1. Mastodon SECOND (with /* catch-all)
    @mastodon_web path /api/* /auth/* ... /*
    handle @mastodon_web { reverse_proxy http://127.0.0.1:3000 }

    # 2. Other apps THIRD
    handle_path /app* { ... }
    handle /ai/* { reverse_proxy localhost:8000 }
}
```

```caddy
domain.com {
    # App API/asset paths must come FIRST
    @app path /api/* /auth/* /public/* /assets/* /packs/*
    handle @app {
        reverse_proxy http://127.0.0.1:3000
    }

    # Root: show internal page (e.g., public timeline) without URL change
    handle {
        rewrite * /public/local
        reverse_proxy http://127.0.0.1:3000
    }
}
```

**How it works**: Caddy rewrites the request path to `/public/local` internally before sending to the backend. The backend receives `/public/local` and returns the appropriate page. The browser's URL stays at `/`.

**When to use**: Any SPA app where the root URL shows a landing/login page but you want public content instead.

### Pitfalls

- **`handle` ordering**: Named path handles must come before the catch-all root `handle`. Caddy evaluates `handle` blocks top-to-bottom; the first match wins.
- **SPA behavior**: The initial server response is just an HTML shell. The JavaScript router reads the URL path to determine what to render. The `rewrite` ensures the path the JS router sees matches the desired internal page.
- **Cloudflare cache**: After changing root behavior, purge Cloudflare cache (orange cloud domains) immediately so visitors see the new content.

### Reference

See `references/caddy-mastodon-proxy.md` for a complete Mastodon deployment example with port mapping and public timeline paths.

## CORS Configuration

Configuring CORS (Cross-Origin Resource Sharing) in Caddy when reverse-proxying to upstream backends requires care — especially when `withCredentials: true` is used (cookies, auth tokens).

### `header_down` vs `header` for Response Headers

| Directive | Location | Behavior | Use Case |
|-----------|----------|----------|----------|
| `header` | In a `handle` block (before or after `reverse_proxy`) | **Appends** to upstream response headers. If the upstream already sends the same header, both values appear in the response. | Adding headers the backend doesn't set (e.g., `Cache-Control`) |
| `header_down` | **Inside** a `reverse_proxy` block | **Replaces** upstream response headers. The upstream's header is removed and only Caddy's value is returned. | Overriding upstream CORS headers (`Access-Control-Allow-Origin`) |

**🔴 Critical:** When the upstream backend (Nginx, PHP, Node.js, etc.) sends `Access-Control-Allow-Origin: *` and Caddy uses `header` to set `Access-Control-Allow-Origin: https://specific.domain.com`, both headers appear in the response. The browser's CORS check fails because it sees conflicting origins.

**Fix:** Use `header_down` inside the `reverse_proxy` block to replace upstream headers:

```caddy
handle @my_api {
    reverse_proxy localhost:225 {
        header_down Access-Control-Allow-Origin "https://specific.domain.com"
        header_down Access-Control-Allow-Credentials "true"
        header_down Vary "Origin"
    }
}
```

### Preflight (OPTIONS) Handling

Non-simple CORS requests (those with non-standard headers like `X-Requested-With`, custom `Content-Type`, or `Authorization`) trigger a browser preflight `OPTIONS` request before the actual request.

#### Dynamic Origin Handler

Handle preflights with the correct origin based on the requesting domain:

```caddy
@cors_preflight method OPTIONS
handle @cors_preflight {
    @origin_is_loops header Origin *loops.privseai.com*
    @origin_is_app header Origin *app.privseai.com*
    header @origin_is_loops Access-Control-Allow-Origin "https://loops.privseai.com"
    header @origin_is_app Access-Control-Allow-Origin "https://app.privseai.com"
    header Access-Control-Allow-Methods "GET, POST, PUT, DELETE, PATCH, OPTIONS"
    header Access-Control-Allow-Headers "*"
    header Access-Control-Allow-Credentials "true"
    header Access-Control-Allow-Private-Network "true"
    header Vary "Origin"
    respond 204
}
```

**Key points:**
- `respond 204` terminates handler processing — no downstream handlers run
- The preflight handler must come BEFORE the actual API handler in the file
- `Access-Control-Allow-Headers: *` covers all non-standard headers (including `X-Requested-With`)
- `Vary: Origin` tells caches the response varies by origin

#### `withCredentials: true` Requirement

When the frontend uses `withCredentials: true` (or `credentials: 'include'` in fetch):
- `Access-Control-Allow-Origin` MUST be the **exact origin** (`https://specific.domain.com`), NOT `*`
- `Access-Control-Allow-Credentials: true` MUST be present
- The preflight response must include `Access-Control-Allow-Credentials: true`

### Why `ERR_NETWORK` / "Failed to Fetch"

The browser shows `ERR_NETWORK` or "Failed to fetch" when a CORS preflight fails. Common causes:

| Symptom | Cause | Fix |
|---------|-------|-----|
| `fetch()` works but `fetch()` with `X-Requested-With` fails | `X-Requested-With` is a non-simple header → triggers preflight → preflight returns wrong origin | Fix preflight handler or drop the header |
| CORS headers exist in `curl` but browser fails | Multiple `Access-Control-Allow-Origin` headers (upstream `*` + Caddy's specific origin) | Use `header_down` to replace, not `header` to append |
| Response is 200 with correct CORS but preflight fails | Preflight is handled by a DIFFERENT handler that returns wrong origin | Check handler order in Caddyfile — the preflight handler must match BEFORE generic ones |

### Identifying CORS Issues

```bash
# Test the actual GET/POST request
curl -s -D- "https://api.example.com/endpoint" \
  -H "Origin: https://frontend.example.com" \
  -o /dev/null | grep -i "access-control"

# Test the preflight (with non-simple headers)
curl -s -D- -X OPTIONS "https://api.example.com/endpoint" \
  -H "Origin: https://frontend.example.com" \
  -H "Access-Control-Request-Method: GET" \
  -H "Access-Control-Request-Headers: x-requested-with" \
  -o /dev/null | grep -i "access-control\|^HTTP"
```

**Note:** `curl` may succeed while the browser fails because the browser enforces the CORS spec strictly (rejects duplicate headers, checks specific origin matching), while `curl` simply returns whatever headers the server sends.

### Caddy `path` Matcher Pitfall

**Caddy's `path` matcher does NOT treat `*` as a wildcard inside the pattern string.** The glob `*` is only recognized when it appears as a standalone path segment separator:

| Pattern | Matches | Does NOT match |
|---------|---------|---------------|
| `path /api/v1/*` | `/api/v1/anything`, `/api/v1/config` | `/api/v1` (no trailing slash) |
| `path /api/v1*` | LITERAL `/api/v1*` (the asterisk character!) | `/api/v1/config` |

**Correct prefix matching:** Always use `path /prefix/*` (with trailing `/*`) to match all paths under a prefix.

**Wrong:**
```
@api path /api/v1*          # Matches literal "/api/v1*", NOT "/api/v1/config"
```

**Correct:**
```
@api path /api/v1/*         # Matches "/api/v1/config", "/api/v1/users", etc.
```

### CORS Pitfalls Checklist

- [ ] `header_down` is used INSIDE `reverse_proxy {}` to replace upstream headers (not `header` outside it)
- [ ] Preflight handler uses `respond 204` and comes before the API handler
- [ ] `Access-Control-Allow-Origin` is the exact origin (not `*`) when `withCredentials: true`
- [ ] `Access-Control-Allow-Credentials: true` is set on both preflight and actual responses
- [ ] No duplicate `Access-Control-Allow-Origin` headers in the response
- [ ] S3/object-store proxy blocks also have CORS headers if accessed cross-origin
- [ ] Caddyfile uses consistent indentation (tabs, not spaces) — mixed indent causes handlers to be outside site blocks

### References

- `references/laravel-s3-storage.md` — Full-stack Laravel S3 storage with MinIO/RustFS: AWS_URL path matching, legacy file key normalization, Docker .env lifecycle, thumbnail URL pitfalls
- `references/caddy-cors-debugging.md` — Real-world CORS debugging transcript (Loops + Mastodon + Flutter app on api.privseai.com)

### Cross-Domain Menu System

See `references/dada-universe-crossdomain.md` for deploying the DADA Universe shared menu system (shell.html + menu.js with pathname detection) across multiple domains via Caddy redirect + handle_path.

## See Also

### Absorbed Skills

This skill has absorbed the following narrower sibling skills whose content is now covered here or in the references above:
- **caddy-multi-app-hosting**: Caddy sub-path hosting specifics (Astro CSS path, image 404s, modular Caddyfile debugging)
- **caddy-multi-app-deployment**: Multi-framework deployment (WordPress coexistence, Korean design preferences, deploy verification)
- **multi-app-deployment**: Flutter SPA + Astro under single domain, Flutter service worker interception
