# Device Guest Session (Cross-Subdomain Browser Fingerprint)

A lightweight device identification system using browser fingerprinting, localStorage, and cross-subdomain cookies. No login required — users get a persistent device ID across all `.privseai.com` subdomains.

## Architecture

```
privseai.com (any subdomain)
    │
    ▼ <script src="/device-id.js" defer>
    │
    ▼ JS runs:
    1. Generate fingerprint (UA, screen, WebGL, timezone → hash UUID)
    2. Store in localStorage (dada_device_id)
    3. Set cookie domain=.privseai.com (dada_device)
    │
    ▼ Cross-subdomain cookie
    All *.privseai.com services share the same device ID
    │
    ▼ /device-auth/ page
    Shows device ID, optional account linking, "나중에" button
```

## Components

| File | Path | Purpose |
|------|------|---------|
| `device-id.js` | `/var/www/device-auth/device-id.js` | Fingerprint generation, localStorage, cookie |
| `index.html` | `/var/www/device-auth/index.html` | Device auth page: show ID, link account, "나중에" |
| Caddy routes | In each domain's Caddy block | `/device-id.js` + `/device-auth*` → `file_server` |

## Caddy Route Setup

Add to EVERY domain block where you want device identification:

```caddyfile
subdomain.privseai.com {
    handle /device-id.js {
        root * /var/www/device-auth
        file_server
    }
    handle_path /device-auth* {
        root * /var/www/device-auth
        file_server
    }
    # ... existing proxy/routing rules ...
}
```

The routes must be added BEFORE catch-all handlers or reverse_proxy directives. Test each:

```bash
curl -sI "https://domain.com/device-id.js" -o /dev/null -w "%{http_code}\n"
curl -sI "https://domain.com/device-auth/" -o /dev/null -w "%{http_code}\n"
```

## Script Injection into HTML Pages

For each service, inject `<script src="/device-id.js" defer>` into the HTML `<head>`:

### Mastodon (HAML template)
```haml
%script{ src: "/device-id.js", defer: true }
```
Add to `application.html.haml` — Docker bind mount at `/root/dada-universe/services/mastodon/application.html.haml`. Changes take effect immediately (bind mount, no restart needed).

### Next.js
Edit `_app.tsx` or `_document.tsx`, then rebuild:
```tsx
import Head from 'next/head';
export default function App({ Component, pageProps }: AppProps) {
  return (
    <>
      <Head>
        <script src="/device-id.js" defer />
      </Head>
      <Component {...pageProps} />
    </>
  );
}
```

### Flutter Web (SPA)
Add `<script src="/device-id.js" defer>` to `web/index.html` before build, or to built `build/web/index.html` before deploy.

### Laravel (Blade templates)
Add to the root layout (`resources/views/app.blade.php`):
```blade
<script src="/device-id.js" defer></script>
```

### Static HTML pages
Add directly in `<head>`:
```html
<script src="/device-id.js" defer></script>
```

## Cookie Behavior

- **Domain:** `.privseai.com` — shared across all subdomains
- **Name:** `dada_device`
- **Value:** UUID (hash of browser fingerprint + timestamp + random)
- **Max-Age:** 365 days
- **SameSite:** Lax (works for same-site navigation)

Once set (e.g., from privseai.com), all subdomains receive the cookie on every HTTP request — even without loading device-id.js on that subdomain.

## API Surface

Available globally as `window.__deviceAuth`:

| Method/Property | Returns | Purpose |
|----------------|---------|---------|
| `window.__deviceAuth.id` | string | Current device UUID |
| `window.__deviceAuth.getInfo()` | `{id, created, linked}` | Full device info |
| `window.__deviceAuth.setLinked(account, username)` | void | Link a Mastodon/user account |
| `localStorage.getItem('dada_device_id')` | string \| null | Direct access |
| `document.cookie` (parse `dada_device=`) | string \| null | Server-side access |

## Device Auth Page

The `/device-auth/` page shows:
- Current device ID
- Creation timestamp
- Linked account (if set)
- "계정 연결하기" button → account/password form (localStorage only)
- "나중에" button → redirects back to referring page or home

## Cross-Domain Limitation

Cookie is set for `.privseai.com`. Other domains (`muhantube.com`, `peertube.kbizhub.com`, etc.) do NOT share it. Workaround: use a page on `privseai.com` as an auth bridge (redirect → set cookie → redirect back).

## Service Removal Pattern

When removing a service that had device-id.js routes:

```bash
# Remove Caddy block via Python, then:
sudo caddy validate --config /etc/caddy/Caddyfile 2>&1 | tail -1
sudo systemctl reload caddy 2>/dev/null
pm2 delete service-name 2>/dev/null   # if PM2-managed
docker stop container 2>/dev/null     # if Docker
```

## Pitfalls

- **social.privseai.com needs its own routes** — Caddyfile.mastodon is a SEPARATE block. Routes on privseai.com do NOT apply.
- **HAML uses relative paths** — `src="/device-id.js"` resolves against current domain. Caddy must serve it on each domain.
- **SameSite=Lax** — Cookie not sent on cross-site requests. Set `SameSite=None; Secure` for cross-site.
- **Private browsing** — localStorage cleared when window closes, device ID regenerated.
- **Caddy route order** — device-id.js routes MUST come BEFORE catch-all reverse_proxy.