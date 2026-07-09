# DADA Nav Deployment Verification Checklist

After any nav change (URL update, new link, CSS tweak), run this checklist end-to-end before declaring done.

## 1. HAML → Verify Source

```bash
grep "🔑 Login\|🔗 다링크\|dada-nav" /root/mastodon/custom/views/layouts/application.html.haml
```

Confirm the `href` values match what you intended.

## 2. CSS → Verify Selector Matches New URL

**Critical:** If the login button URL changed, the CSS selector must also be updated.

| URL pattern | CSS selector needed |
|-------------|-------------------|
| `/auth/sign_in` | `[href*="/auth/sign_in"]` |
| `privseai.com/@dada` | `[href*="privseai.com/@dada"]` or `[href*="Login"]` |
| Any URL with "Login" text | `[href*="Login"]` (most stable — survives URL changes) |

**Preferred approach:** Use a dedicated class name on the `<a>` element (e.g. `class: "login-btn"`) instead of URL-based selectors. Class-based selecters never break from URL changes.

Check the live CSS file:
```bash
grep "href.*Login\|dada-nav-links a\[href" /root/mastodon/custom/public/dada-nav.css
```

If the selector references an old URL that no longer exists in the HAML, the button will render as un-styled plain text.

## 3. HAML ↔ JS Consistency

For top nav changes: edit HAML only. For tab bar changes: **update BOTH HAML and JS** — the JS `TABBAR_HTML` must match the HAML tab bar exactly (same data-tab values, URLs, icons, and labels).

After editing the JS file, verify no escaping corruption:
```bash
grep -n '\\\\\\' /root/mastodon/custom/public/dada-nav.js
# If output shows triple backslashes (\\\\\\"), rewrite the entire file with write_file instead
```

## 4. CSS Version Bump

In `application.html.haml`, check the `?v=N` query params:
```haml
%link{ rel: "stylesheet", href: "/dada-nav.css?v=6" }/
%script{ src: "/dada-nav.js?v=13", defer: true }
```

Increment `v=6 → v=7` (or whatever the next integer is) after any CSS/JS edit.

## 5. Container Restart

```bash
cd /root/mastodon && docker compose restart web
```

**Wait** until `docker ps | grep mastodon-web` shows `(healthy)` — typically 15-30s. Cloudflare may return 502 during this window; retry after health check passes.

## 6. Visual Verification (Browser)

1. Visit `https://privseai.com/explore` (non-logged-in view)
2. Confirm "🔑 Login" appears in the DADA top nav with purple pill styling
3. Click the button — confirm it navigates to the correct URL
4. Visit `https://privseai.com/auth/sign_in` (login page) — confirm button still renders
5. Hover the button — confirm hover effect (lifts, shadow appears)

## 7. End-to-End Smoke Test

| Path | Expected | Check |
|------|----------|-------|
| `social.privseai.com/explore` | Top nav shows: 홈 · 라이브방송 · 비디오 · Apps · Chat · 다링크 | ✅ |
| `social.privseai.com` | Top nav renders, links work | ✅ |
| Click 각 링크 | Correct URL resolves, page renders | ✅ |
