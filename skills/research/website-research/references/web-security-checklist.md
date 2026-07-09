# External Web Application Security Assessment Checklist

Systematic black-box security assessment of a live web application. Covers HTTP headers, API exposure, CMS-specific vulnerabilities, configuration leakage, and common misconfigurations. Complements the broader business/legal analysis in the parent skill.

## When to Use

User asks to analyze security vulnerabilities of a live website URL. The target is a deployed web app accessible over HTTP/HTTPS — no source code checkout or local scanning tool needed.

## Methodology

### Phase 1: HTTP Security Headers

Check response headers from the main page:

```bash
curl -sI https://example.com/ | grep -iE 'content-security-policy|x-frame-options|x-xss-protection|referrer-policy|permissions-policy|strict-transport-security|x-content-type-options|access-control'
```

**What to check for each header:**

| Header | Expected | Risk if Missing |
|--------|----------|-----------------|
| `Content-Security-Policy` | Present with script-src, object-src restrictions | XSS, data injection |
| `X-Frame-Options` | `DENY` or `SAMEORIGIN` | Clickjacking |
| `X-Content-Type-Options` | `nosniff` | MIME sniffing attacks |
| `Strict-Transport-Security` | `max-age=31536000+` | HTTPS downgrade |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | Referrer leakage |
| `Permissions-Policy` | Restrict camera/mic/geolocation | Feature abuse |
| `Access-Control-Allow-Origin` | Not set or restricted | CORS misconfiguration |

### Phase 2: REST/JSON API Information Disclosure

For WordPress sites:

```bash
# User enumeration (CRITICAL)
curl -s "https://example.com/wp-json/wp/v2/users/"
# Check for 200 OK — if so, usernames, slugs, and Gravatar hashes leaked

# Available routes
curl -s "https://example.com/wp-json/wp/v2/" | jq '.routes | keys'

# Page content (check if content is public)
curl -s "https://example.com/wp-json/wp/v2/pages?per_page=3" | head -500

# Comments (check for spam/unauth visibility)
curl -s "https://example.com/wp-json/wp/v2/comments"

# Media library (check for private media paths)
curl -sI "https://example.com/wp-json/wp/v2/media"

# Elementor templates (if Elementor detected)
curl -s "https://example.com/wp-json/wp/v2/elementor_library"

# oEmbed metadata
curl -s "https://example.com/wp-json/oembed/1.0/embed?url=https://example.com/"
```

**For non-WordPress sites**, try the same principle — probe common API endpoints:
```bash
curl -sI "https://example.com/api/"
curl -sI "https://example.com/graphql"
curl -sI "https://example.com/v1/"
curl -sI "https://example.com/.netlify/functions/"
```

### Phase 3: CMS-Specific Checks

#### WordPress Targets

```bash
# Version disclosure (meta tag)
curl -s https://example.com/ | grep -i 'generator'

# Readme (version confirmed)
curl -sI https://example.com/readme.html

# XML-RPC (brute force vector)
curl -sI https://example.com/xmlrpc.php

# RSD
curl -s https://example.com/xmlrpc.php?rsd

# Install/Upgrade pages (re-install risk)
curl -sI https://example.com/wp-admin/install.php
curl -sI https://example.com/wp-admin/upgrade.php

# Cron (DDoS vector)
curl -sI https://example.com/wp-cron.php

# Admin login (2FA check)
curl -sI https://example.com/wp-admin/
curl -sI https://example.com/wp-login.php
```

#### Plugin/Theme Version Detection

```javascript
// From browser console
const scripts = Array.from(document.querySelectorAll('script'));
scripts.filter(s => s.src).map(s => {
  const match = s.src.match(/ver=([^&"']+)/);
  return { src: s.src.substring(0,80), version: match ? match[1] : 'none' };
});
```

Known vulnerable plugins to flag: Elementor, WooCommerce, Jetpack, Contact Form 7, Gravity Forms, Yoast SEO, Wordfence (old versions).

### Phase 4: Configuration & Sensitive File Exposure

```bash
# Source control
curl -sI https://example.com/.git/HEAD
curl -sI https://example.com/.git/config

# Environment/config
curl -sI https://example.com/.env
curl -sI https://example.com/.env.local
curl -sI https://example.com/.env.production

# CMS-specific backups
curl -sI https://example.com/wp-config.php.bak
curl -sI https://example.com/wp-config.php~
curl -sI https://example.com/wp-config.php.old
curl -sI https://example.com/wp-content/debug.log

# Hosting-specific
curl -sI https://example.com/.well-known/
curl -sI https://example.com/adminer.php
curl -sI https://example.com/phpinfo.php
```

### Phase 5: JavaScript Code-Level Analysis

```javascript
// Browser console: check for embedded secrets, API keys, endpoints
const pageText = document.body.innerText;

// Check localStorage/sessionStorage for sensitive data
const ls = {...localStorage};
const ss = {...sessionStorage};

// Service worker registration
navigator.serviceWorker?.controller;

// Check for eval(), innerHTML, dangerouslySetInnerHTML sinks (XSS vectors)
const scripts = Array.from(document.querySelectorAll('script'));
scripts.filter(s => !s.src && s.textContent.includes('innerHTML'));
```

Also check custom directories outside standard CMS structure:
- `/.cloud/` — Elementor Cloud custom modules
- `/_next/` — Next.js static paths
- Custom non-standard modules (e.g., MCP bridge scripts on a banking site — red flag)

**Unusual custom script analysis:** When the site loads scripts from non-standard paths (e.g., `/.cloud/module/mcp-to-angie-connector/`), investigate them:
```javascript
// Fetch and inspect unusual scripts
fetch(scriptUrl).then(r => r.text()).then(code => {
  // Check for: postMessage IPC, MCP protocol, local SDK detection,
  // MessageChannel, agent registration queues, remote control capabilities
  const signals = ['MCP', 'postMessage', 'MessageChannel', 'Angie', 'agent'];
  signals.forEach(s => {
    if (code.includes(s)) console.log(`Found signal: ${s}`);
  });
});
```
Flag: AI agent communication bridges (MCP/Angie) embedded in banking/finance sites are anomalous — they imply the site is designed for programmatic agent interaction, not typical web browsing. Document the finding in the report.

### Phase 6: Authentication & Session Analysis

```javascript
// Cookie security inspection
document.cookie
// Check: HttpOnly, Secure, SameSite, Path attributes
```

```bash
# Login page analysis
curl -sI https://example.com/wp-login.php
# Check: reCAPTCHA presence, CSRF tokens, rate limiting headers (429), 2FA

# POST to login (check response for rate limiting)
curl -s -o /dev/null -w "%{http_code}" -X POST \
  -d "log=test&pwd=test" \
  https://example.com/wp-login.php
```

### Phase 7: Technology Fingerprinting via HTML Source

```bash
# Full HTML source extraction (first 100 lines)
curl -s https://example.com/ | head -100

# Look for meta generator tags
curl -s https://example.com/ | grep -o '<meta name="generator"[^>]*>'

# Look for data-* attributes that reveal framework versions
# e.g., data-elementor-type, data-e-type for Elementor
```

### Phase 8: Cache & CDN Analysis

```bash
# Check caching behaviour
curl -sI https://example.com/ | grep -i 'cf-cache-status\|x-cache\|cache-control\|age'

# Cold start check
curl -sI https://example.com/ | grep -i 'ec-coldstart'
```

## Presentation: Risk Classification

After gathering results, classify each finding:

| Severity | Definition | Example |
|----------|------------|---------|
| CRITICAL | Direct exploitation possible, no auth needed | User enumeration via REST API, xmlrpc multicall |
| HIGH | Exploitable with some preconditions | Missing CSP + XSS vector, exposed backup files |
| MEDIUM | Limited impact or chained with other issues | Missing X-Frame-Options, version disclosure |
| LOW | Defense-in-depth, minor information leak | oEmbed metadata, Gravatar hash exposure |
| INFO | No direct threat but notable | CDN provider, hosting platform, tech stack |

## Pitfalls

- ⚠️ **REST API that returns 200 with empty data is still a vulnerability** — the endpoint is public, it just happens to have no records yet
- ⚠️ **Cloudflare/CDN may hide some headers** — the backend may have headers that CDN strips. Always note "as seen from CDN edge"
- ⚠️ **Do NOT attempt exploitation** — this is a passive/read-only assessment. No SQL injection, XSS payload, or brute force attempts
- ⚠️ **Some WordPress hosts block /wp-json/wp/v2/users/ from external IPs** — if 403/404, try from browser (it may work from JS)
- ⚠️ **A 404 on /.git/HEAD doesn't mean .git doesn't exist** — some servers return 404 for all dotfiles. Check /robots.txt for disallowed paths
- ⚠️ **wp-cron.php returning 200 doesn't mean it runs** — it returns 200 even when disabled; check if there's a server-side cron alternative
- ⚠️ **reCAPTCHA on login doesn't protect against XML-RPC** — xmlrpc.php bypasses reCAPTCHA entirely (common WordPress blindspot)
- ⚠️ **Elementor Cloud hosting's ec-coldstart header** — if empty, site is cached (good); if has timestamp, it was a cold start (not great for user experience, not a security issue)
- ⚠️ **When the user specifically asks "보안취약점" (security vulnerability), always show findings in Korean with 적색(red)/황색(yellow)/녹색(green) severity if the conversation language is Korean**
