# Caddy Path Matching: `handle` vs `handle_path` — Debugging Guide

## The Problem

Static assets (CSS, images) return 0 bytes or 404 via HTTPS but exist on disk. Or the wrong HTML page is served at a subdirectory path.

## Root Cause

Caddy's `handle` and `handle_path` differ in whether they strip the matched URL prefix before looking up files:

```
Request: /payment/index.html

handle /payment/*  →  root/payment/index.html  ✅ (prefix preserved)
handle_path /payment/*  →  root/index.html  ❌ (prefix stripped)
```

## Diagnosis

```bash
# 1. Check what HTML is served
curl -sk https://domain.com/payment/ | grep -o 'data-astro-cid-[^"]*' | head -1
# → Expected: component ID from the correct layout

# 2. Check CSS file size
curl -sk "https://domain.com/payment/_astro/foo.css" | wc -c
# → 0 means wrong path resolution

# 3. Check file existence on disk
ls -la /var/www/app-dir/_astro/foo.css
# → File exists but HTTPS returns 0 = path mismatch

# 4. Compare linked CSS vs actual CSS
HTML_LINKED=$(curl -sk https://domain.com/payment/ | grep -oP '/_astro/index[^"]*\.css')
curl -sk "https://domain.com/payment$HTML_LINKED" | wc -c
```

## Correct Configuration Patterns

### Pattern A: Astro site at `/payment/`

**File structure:**
```
/var/www/astro-payment/
├── index.html           (root - NOT served at /payment/)
├── payment/
│   └── index.html       (served at /payment/)
├── _astro/
│   └── index.abc.css    (served at /payment/_astro/)
└── images/
    └── photo.jpg        (served at /payment/images/)
```

**Caddy config:**
```caddy
# Assets — strip /payment prefix so _astro/foo.css is found
handle_path /payment/_astro/* {
    root * /var/www/astro-payment
    file_server
}

# Pages — preserve /payment prefix so payment/index.html is found
handle /payment/* {
    root * /var/www/astro-payment
    file_server
}
```

### Pattern B: Different root for assets

```caddy
handle_path /payment/_astro/* {
    root * /var/www/astro-payment/_astro
    file_server
}
```

With this, `/payment/_astro/foo.css` → looks for `/var/www/astro-payment/_astro/foo.css` ✅

### Pattern C: Same-level site (root domain)

```caddy
# No subdirectory — simpler
handle {
    root * /var/www/my-site
    file_server
}
```

## Verification

```bash
# After fixing, verify all components
echo "=== Page ==="
curl -sk -o /dev/null -w "%{http_code}" https://domain.com/payment/
echo ""
echo "=== CSS ==="
CSS=$(curl -sk https://domain.com/payment/ | grep -oP '/_astro/index[^"]*\.css')
curl -sk "https://domain.com/payment$CSS" | wc -c
echo "bytes"
echo "=== Image ==="
curl -sk -o /dev/null -w "%{http_code}" https://domain.com/payment/images/photo.jpg
echo ""
echo "=== Mobile ==="
curl -sk -o /dev/null -w "%{http_code}" \
  -H "User-Agent: Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/124.0.0.0 Mobile" \
  https://domain.com/payment/
echo ""
```
