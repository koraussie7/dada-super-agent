# OnlyFans Scraper — Playwright Auth + requests Download

When `ofscraper` or cookie-based scraping fails due to Cloudflare/anti-bot, use **Playwright for authentication** then `requests` for API + download.

## Auth Strategy: Playwright → requests

Login to OnlyFans via headless Chromium, capture auth tokens, then use `requests` for all API calls.

```python
from playwright.sync_api import sync_playwright
import requests

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True,
        args=["--disable-blink-features=AutomationControlled", "--no-sandbox"])
    context = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) ... Chrome/120.0.0.0 ...",
        viewport={"width": 1920, "height": 1080},
    )
    context.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
    """)
    page = context.new_page()
    
    # Accept cookies
    page.goto("https://onlyfans.com", timeout=60000)
    try:
        page.locator("button:has-text('ACCEPT ALL')").first.click()
    except: pass
    page.wait_for_timeout(2000)
    
    # Login
    page.locator('input[type="email"]').first.fill("email@example.com")
    page.locator('input[type="password"]').first.fill("password")
    page.locator('button[type="submit"]').first.click()
    page.wait_for_timeout(8000)
    
    # Get auth from localStorage
    ls = page.evaluate("() => localStorage.getItem('initObject')")
    import json
    auth = json.loads(ls)
    
    # Extract tokens
    session = requests.Session()
    session.headers.update({
        "x-bc": auth["xbc"],
        "user-id": str(auth["id"]),
        "x-token": auth["token"],
        "User-Agent": "Mozilla/5.0 ...",
        "Referer": "https://onlyfans.com/",
    })
    
    cookies = context.cookies()
    for c in cookies:
        session.cookies.set(c['name'], c['value'])

# Now use session for API calls
resp = session.get(f"https://onlyfans.com/api/v2/users/{username}/posts",
    params={"limit": 10, "order": "publish_date_desc"})
```

## Key Points

- **Cloudflare bypass**: Playwright handles Cloudflare JS challenges automatically
- **Auth storage**: After login, `localStorage['initObject']` contains `token`, `xbc`, `id`, `uuid`
- **No `sign` header**: The `x-bc` + `x-token` headers are sufficient for GET requests
- **Session cookie**: The `sess` cookie from the browser context is also needed — extract from `context.cookies()`
- **Rate limiting**: Add 1s delay between creators, 0.5s between requests within a creator

## Download Pattern

```python
resp = session.get(media_url, stream=True)
with open(filepath, 'wb') as f:
    for chunk in resp.iter_content(8192):
        if chunk: f.write(chunk)
```

## ⚠️ reCAPTCHA Blocker (Critical)

As of May 2026, **OnlyFans requires reCAPTCHA on every login attempt**. Even with Playwright or nodriver, clicking the "LOG IN" button triggers a reCAPTCHA "I'm not a robot" checkbox. Without solving it, the API returns:

```
POST https://onlyfans.com/api2/v2/users/login → 400
{"error": {"code": 0, "message": "Something went wrong. [29141B1D]"}}
```

The `[29141B1D]` error code = missing/invalid CAPTCHA token.

### Mitigation Strategies

| Approach | Cost | Effort | Reliability |
|----------|------|--------|-------------|
| **2captcha / capsolver** (API key) | ~$3/1k solves | Low | High |
| **Manual cookie injection** (user provides auth from own browser) | Free | Low (once) | High |
| **X/Twitter OAuth** login path | Free | Medium | Untested |
| **nodriver** (better stealth) | Free | Medium | Low (still hit CAPTCHA) |

### 2captcha Integration

```bash
pip3 install twocaptcha capsolver
```

Then in Playwright: detect reCAPTCHA iframe, get sitekey, send to 2captcha API, inject the token, submit.

### Manual Cookie Injection (Recommended for single-use)

Ask the user to:
1. Log in to OnlyFans in their own browser
2. Open DevTools (F12) → Console
3. Run: `copy(document.cookie)`
4. Paste the cookie string

Then inject into the requests session:

```python
for pair in cookie_string.split('; '):
    k, v = pair.split('=', 1)
    session.cookies.set(k, v)
```

Plus extract `x-bc`, `user-id`, and `x-token` from `localStorage.initObject` (same browser, same console):

```js
copy(JSON.stringify(JSON.parse(localStorage.getItem('initObject')).value))
```

## When Playwright Fails

- Check if login page loaded (screenshot with `page.screenshot(path="/tmp/debug.png")`)
- **reCAPTCHA appears after clicking login** (visible in post-login screenshot) — this is the primary blocker
- If `localStorage['initObject']` doesn't have `token`, login didn't complete due to CAPTCHA or wrong credentials
- Look for the reCAPTCHA checkbox in the 2nd screenshot
- Alternative: extract `vuexSession` from `sessionStorage` for partial auth data (but this won't contain a valid token without successful login)

## Tools Available on privseai Server

All installed and ready:

| Tool | Path | Purpose |
|------|------|---------|
| **Playwright** | `pip3 install playwright` | Headless Chromium automation |
| **nodriver** | `pip3 install nodriver` | Better anti-detection than Playwright |
| **cloudscraper** | `pip3 install cloudscraper` | Cloudflare bypass for direct HTTP |
| **ofscraper v3.14.7** | `/opt/ultimascraper-venv/bin/ofscraper` | Full OF CLI scraper (needs auth.json) |
| **2captcha/capsolver** | `pip3 install twocaptcha capsolver` | Paid CAPTCHA solving |

### nodriver Login Pattern

nodriver (installed) has better anti-bot detection than Playwright because it patches more `navigator` properties. Basic login:

```python
import nodriver as uc, asyncio

async def login():
    browser = await uc.start(headless=True)
    page = await browser.get("https://onlyfans.com")
    await asyncio.sleep(8)
    
    email_input = await page.find("input[type='email']", timeout=10)
    await email_input.send_keys("email@example.com")
    
    pwd_input = await page.find("input[type='password']", timeout=5)
    await pwd_input.send_keys("password")
    
    login_btn = await page.find("button[type='submit']", timeout=5)
    await login_btn.click()
    await asyncio.sleep(10)
    
    auth_data = await page.evaluate(
        "Object.fromEntries(Object.keys(localStorage).map(k => [k, localStorage.getItem(k)]))"
    )
```

**nodriver API quirks**: `.title` is a property not method, no `.content()` use `.evaluate("document.documentElement.outerHTML")` instead.

### ofscraper Setup

```bash
# Auth file format
mkdir -p ~/.config/ofscraper
cat > ~/.config/ofscraper/auth.json << 'EOF'
{
  "auth": {
    "sessions": [{
      "uuid": "...",
      "active": true,
      "token": "...",
      "xbc": "...",
      "user_id": "...",
      "name": "..."
    }]
  }
}
EOF

# Run from its own venv
/opt/ultimascraper-venv/bin/ofscraper post_check --username <creator>
```

**Note**: ofscraper 3.14.7 auth.json format changed in recent versions — the `sessions` array format above is correct for this version. Export auth from a real OnlyFans session via browser localStorage (`initObject.value`).

## API Endpoint Discovery

OnlyFans API base changed to `api2/v2/` (not `api/v2/`):

| Endpoint | Purpose |
|----------|---------|
| `https://onlyfans.com/api2/v2/users/login` | Login (POST) |
| `https://onlyfans.com/api2/v2/users/{username}/posts` | Creator posts |
| `https://onlyfans.com/api2/v2/users/me` | Current user |
| `https://onlyfans.com/api2/v2/posts/login` | Public feed |

The old `https://onlyfans.com/api/v2/*` endpoints return 404. The `XHR` / `fetch` calls in the browser all use `api2/v2/`.

## Comparison with ofscraper

| Tool | Auth Method | Pros | Cons |
|------|------------|------|------|
| ofscraper v3.14.7 | auth.json (sessions array) | Feature-rich CLI, batch ops, dynamic signing rules | Heavy deps, needs venv, auth format changes |
| Playwright + requests | Browser login | Works with Cloudflare | Slower, blocked by CAPTCHA |
| nodriver + requests | Better stealth browser | Less bot detection than Playwright | Same CAPTCHA issue |
| 2captcha + Playwright | Paid CAPTCHA solving | Fully automated | Costs ~$3/1k solves |
