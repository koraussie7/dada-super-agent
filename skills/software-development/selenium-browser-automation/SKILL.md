---
name: selenium-browser-automation
description: Set up and use Selenium + Chrome on headless Linux for browser automation — virtual display (Xvfb), Windows user-agent spoofing, React/Vue SPA interaction patterns, and file upload automation via Telegram Web.
---

# Selenium Browser Automation

Setup and patterns for automating web browsers with Selenium on headless Linux servers, including large file uploads, SPA interaction, and dropshipping supplier automation.

## Setup

### Chrome Installation (not snap)
```bash
wget -q -O /tmp/chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
dpkg -i /tmp/chrome.deb || apt-get install -f -y
```
The `chromium-browser` apt package is a snap wrapper — always install Google Chrome directly.

### Virtual Display (Xvfb)
```bash
apt-get install -y xvfb
Xvfb :99 -screen 0 1920x1080x24 -ac -nolisten tcp &
export DISPLAY=:99
```
Use terminal(background=true) to start Xvfb, then run Selenium tests in separate foreground calls.

### Chromedriver Version Management with webdriver-manager

The most reliable way to manage chromedriver is using `webdriver-manager` package, which auto-downloads the matching version:

```python
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

opts = webdriver.ChromeOptions()
# ... options ...
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=opts)
```

This replaces manual chromedriver management and avoids version mismatch errors.

### Webdriver-Manager Installation
```bash
pip install webdriver-manager
```

When Chrome auto-updates, webdriver-manager detects the new version and downloads the matching chromedriver on next run.

### Manual Chromedriver Install (Legacy)
```bash
wget -q -O /tmp/chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
dpkg -i /tmp/chrome.deb || apt-get install -f -y
```

### Selenium
```bash
pip3 install selenium
```
Selenium Manager auto-manages chromedriver. No manual driver download needed.

### Image Processing Tools (QR Code Capture)
```bash
apt-get install -y imagemagick   # convert for cropping screenshots
apt-get install -y zbar-tools    # zbarimg for decoding/verifying QR codes
```

## Chrome Options (Recommended)

```python
from selenium import webdriver

opts = webdriver.ChromeOptions()
for a in [
    "--no-sandbox",                     # required on root
    "--headless=new",                   # Chrome 149+: new headless mode (NOT old --headless)
    "--disable-dev-shm-usage",          # shared memory limits
    "--disable-gpu",                    # no GPU on headless
    "--window-size=1600,900",
    # "--enable-unsafe-swiftshader",    # removed — crashes Chrome 148+
    "--disable-blink-features=AutomationControlled",
    "--lang=en",                        # use EN for predictable text matching
]:
    opts.add_argument(a)
opts.add_argument("--user-data-dir=/path/to/profile")
opts.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36")
opts.add_experimental_option("excludeSwitches", ["enable-automation"])

driver = webdriver.Chrome(options=opts)
# Also override via CDP:
driver.execute_cdp_cmd("Network.setUserAgentOverride", {
    "userAgent": "...", "platform": "Win32"
})
```

## SPA Interaction Patterns

Modern web apps (React, Vue) use `<div contenteditable>` instead of `<input>` elements, and Vue.js SPAs require special care for form input reactivity.

### Vue.js Form Filling: `page.fill()` vs JS evaluate

**For Vue.js SPAs, ALWAYS use Playwright's native `page.fill()` method.** JS evaluate (`execute_script` in Selenium, `page.evaluate()` in Playwright) does NOT trigger Vue's reactivity system — the input's `value` property is set but Vue's watchers don't fire, so the form never registers the data.

```python
# ✅ WORKS with Vue.js — triggers input/change events Vue listens for
await page.fill("input[name='email']", "user@example.com")

# ❌ DOES NOT WORK with Vue.js — sets value but Vue doesn't react
await page.evaluate("document.querySelector('input[name=\"email\"]').value = 'user@example.com'")
```

This applies to Playwright `page.fill()` and Selenium `element.send_keys()`. Both trigger the native DOM events Vue needs. JS `value = x` does not.

### Hidden Checkboxes in Vue.js Forms

Many Vue.js registration forms (e.g., Zendrop) use hidden `<input type="checkbox">` elements styled with CSS opacity/display:none. These are invisible to Playwright's `check()` method:

```python
# ❌ FAILS — checkbox is not visible/stable
await cb.check()  # TimeoutError: element is not visible

# ✅ WORKS — click the associated <label> element instead
labels = await page.query_selector_all("label")
for label in labels:
    txt = await label.text_content() or ""
    if "agree" in txt.lower() or "Terms" in txt or "Privacy" in txt:
        await label.click()
```

The `<label>` element is visible and clickable, and clicking it toggles the hidden checkbox underneath. The label's `for` attribute is linked to the checkbox's `id`.

### JS evaluate fallback (when label clicking fails)

If no labels are present or clicking them doesn't work, use JS to set `checked = true` and dispatch Vue events:

```python
await page.evaluate("""() => {
    const cbs = document.querySelectorAll('input[type="checkbox"]');
    cbs.forEach(cb => {
        cb.checked = true;
        cb.dispatchEvent(new Event('change', { bubbles: true }));
        cb.dispatchEvent(new Event('input', { bubbles: true }));
    });
}""")
```

This bypasses the clickability check but may not trigger Vue reactivity reliably — prefer the label-click approach first.

Modern web apps (React, Vue) use `<div contenteditable>` instead of `<input>` elements.

### Finding Elements
- Use `driver.find_element(By.CSS_SELECTOR, "div[contenteditable='true']")`
- Check `inputmode` attribute: `div[inputmode='decimal']`
- Dump all inputs: `driver.find_elements(By.XPATH, "//*[self::input or self::div[@contenteditable]]")`
- Use `.rect` to find element positions for debugging

### Setting Values (JS required)
For `contenteditable` divs, `send_keys()` may not work. Use JavaScript:
```python
driver.execute_script("""
    var el = arguments[0];
    var text = arguments[1];
    el.textContent = text;
    el.dispatchEvent(new Event('input', {bubbles: true}));
""", element, value)
```

### React Verification Code Inputs (Digit Boxes)
Some React SPAs (Telegram Web, banking apps) use digit boxes overlayed by a hidden input. See `references/telegram-web-phone-login.md` section "Verification Code Entry" for the full technique. Key approach: use JS `textContent` + proper React events on each digit box, then trigger submission via Enter key or form submit. **Never use the native value setter on the hidden input** — it doesn't update the visible digit boxes.

**Important**: Class names use randomized suffixes (e.g. `_digit_87tyg_33`). Always match with `[class*="_digit_"]` CSS partial selector, not exact class names.

### QR Code Capture from SPA Pages
For SPAs that render QR codes via `<canvas>` (e.g. Telegram Web login), the QR is not an `<img>` so it can't be downloaded directly. Capture via screenshot:

1. Wait for the canvas to have non-white pixels (JS check on `getImageData`)
2. Take a full-page screenshot with `driver.save_screenshot()`
3. Crop just the QR code area using ImageMagick: `convert page.png -crop WxH+X+Y qr.png`
4. Verify with `zbarimg qr.png` to ensure it's scannable
5. Extract the decoded `tg://login?token=XXXXX` URL as an alternative delivery method

See `references/telegram-web-phone-login.md` section "QR Code Login (Alternative Path)" for detailed code.

### Clicking Elements
Use `driver.execute_script("arguments[0].click();", el)` instead of `el.click()` to avoid interception by overlays/dropdowns.

### Triggering Dropdown Selection
```python
driver.execute_script("""
    var items = document.querySelectorAll('li');
    for(var i=0; i<items.length; i++) {
        if(items[i].textContent.indexOf('Target') >= 0) {
            ['mousedown','mouseup','click'].forEach(function(evt) {
                items[i].dispatchEvent(new MouseEvent(evt, {
                    bubbles: true, cancelable: true, view: window
                }));
            });
            break;
        }
    }
""")
```

## Locale Pitfall
- `--lang=ko-KR` changes Telegram Web text to Korean ('로그인' instead of 'Sign in', '전화번호' instead of 'phone number').
- Always use `--lang=en` when text matching is needed.
- Check page text for login state: `driver.find_element(By.TAG_NAME, "body").text[:500]`

## Screenshot Debugging
Take screenshots liberally during development:
```python
driver.save_screenshot(f"/path/{name}.png")
```
Compare file sizes: small screenshots (< 20KB) usually indicate blank/error pages.

## Telegram Bot API Limitation
- Bot API file upload limit: **50MB** (direct upload and URL method)
- For files > 50MB (e.g., 1.6GB video): use **Selenium + web.telegram.org** instead
- Web app allows user accounts to upload files up to 2GB

## Chrome 149 Server-Specific Setup

### Version Check
```bash
google-chrome --version  # → Google Chrome 149.0.7827.53
```

### ⚠️ undetected-chromedriver 3.5.5 CRASHES with Chrome 149

**Do NOT retry `uc.Chrome`.** It consistently fails with:
```
WebDriverException: unknown error: cannot connect to chrome at 127.0.0.1:60027
from chrome not reachable
```

### ✅ Working: Selenium + webdriver-manager

Proven working approach on this server (Chrome 149):

**`--headless=new` (NOT `--headless`)** — Chrome 149+ uses the new headless mode by default. Always use `--headless=new` for Chrome 149+.

### Gmail Account Creation (Proven Working)

**Script**: `/root/simple_gmail_creator.py` — created this session, reliably creates Google accounts headlessly.

**Design**:
1. Uses Selenium + webdriver-manager (NOT undetected-chromedriver)
2. Navigates through current Google signup flow (June 2026):
   - Step 1: Name (first + last)
   - Step 2: Birthday & Gender
   - Step 3: Existing email/phone prompt → clicks "Don't have an email address or phone number?"
   - Step 4: Username creation
   - Step 5: Password
   - Step 6: Phone verification → clicks "Skip" button
   - Terms: "I agree" prompt
3. Successfully bypassed phone verification 3/3 times on this server

**Key insight**: Google's June 2026 flow doesn't require phone verification if the "Skip" button exists. The script clicks Skip and the account is created.

```bash
python3 /root/simple_gmail_creator.py
```

Accounts saved to `/root/Gmail_Accounts.txt`. Password: `AutoGmailCreate2026!`

**For older scripts** (`auto_gmail_creator.py` variants): These use undetected-chromedriver which crashes with Chrome 149. Use `simple_gmail_creator.py` instead.

Proven working approach on this server:

```python
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

opts = webdriver.ChromeOptions()
for a in ["--no-sandbox", "--headless=new", "--disable-blink-features=AutomationControlled"]:
    opts.add_argument(a)
opts.binary_location = '/usr/bin/google-chrome'
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=opts)
```

### Automation Priority (User Preference: Selenium First)

User explicitly said "셀레니엄으로 잘해봐" — always try Selenium before Playwright:

1. **🥇 Plain Selenium + webdriver-manager** — proven working on Chrome 149
2. **🥈 Playwright** — fallback, works for Cloudflare-free SPAs, blocked by hCaptcha
3. **❌ undetected-chromedriver** — do NOT use (known crash Chrome 149)
4. **❌ Headless Google login** — always blocked; use OAuth API instead

### hCaptcha Detection

Many dropshipping supplier sites (Spocket, etc.) use hCaptcha that blocks headless automation even with stealth techniques. When hCaptcha appears:
- **❌ Cannot bypass** via any headless automation tool
- **✅ Only option:** User opens the signup URL on their MacBook Chrome and completes the hCaptcha manually
- **Pattern:** Selenium fills form → clicks submit → hCaptcha challenge appears → must switch to manual

### Account Automation Tools (User-Saved)

The user saved these account automation tools (see `dropshipping-automation` skill → `references/account-automation-tools.md`):

| Tool | Purpose | Install |
|------|---------|---------|
| **One CLI** (withoneai/cli) | 400+ platform API access | `npm i -g @withone/cli && one init` |
| **Auto-Gmail-Creator** | Selenium Gmail creator | `pip install selenium requests unidecode fp` |
| **Account-maker-instagram** | Instagram via API (no browser) | `pip install requests user_agent` |

## Google Login Detection & Headless Limitations

Google actively blocks automated login from headless browsers. This is a first-class constraint you'll hit when automating any Google service (Blogger, YouTube, Gmail, etc.).

**Important:** Even non-headless mode via Xvfb (virtual display) triggers Google's CAPTCHA. The detection is NOT just about the headless flag — it's multi-signal: `navigator.webdriver`, Chrome runtime flags, automation event ordering, and behavioral patterns. Playwright with Xvfb non-headless also gets CAPTCHA-blocked.

### Symptom: "This browser or app may not be secure"

When attempting Google login via Selenium/Playwright in headless mode, the URL lands on `v3/signin/rejected` with: "This browser or app may not be secure" / "Try using a different browser". Google's login page detects Selenium's automation flags, headless Chrome fingerprint, or both.

### What DOES NOT Work

| Approach | Result | Why |
|----------|--------|-----|
| Standard Selenium headless | ❌ Detected | `navigator.webdriver=true`, automation flags |
| undetected-chromedriver (`uc.Chrome`) | ❌ Detected | Still leaves detectable fingerprints |
| Playwright headless | ❌ Detected | Headless Chrome fingerprint still detectable |
| **Playwright + Xvfb (non-headless)** | ❌ **CAPTCHA-blocked** | Virtual display doesn't bypass Google's behavioral detection — multi-signal scoring still triggers reCAPTCHA |
| App passwords (Google) | ❌ Web login | App passwords only work for IMAP/SMTP/CalDAV, not Google web login |
| Custom user-agent + CDP overrides | ❌ Still blocked | Google's risk scoring is multi-signal |

### What Works

1. **Regular browser (user's MacBook)** — passes all checks. Export cookies for reuse.
2. **Mail-to-Blogger** — Blogger Settings → Email → enable post-via-email. Send to secret address → auto-publishes.
3. **Google OAuth API (RECOMMENDED)** — For headless servers, use the PKCE out-of-band flow (NOT `run_local_server()` which requires a local browser). See `references/blogger-oauth-setup.md`.
4. **Save cookies after one manual login** — Run Selenium with `--user-data-dir` for persistent profile. User signs in once, subsequent runs reuse cookies.

### Sign-In Link: Blogger Landing Page

The SIGN IN button on `https://www.blogger.com/about/` is found by **uppercase text** "SIGN IN" (always English):

```python
for link in driver.find_elements(By.TAG_NAME, "a"):
    if link.text.strip().upper() == "SIGN IN":
        link.click()
        break
```

### Login Page Selectors (v3)

After clicking SIGN IN, the URL becomes `accounts.google.com/v3/signin/identifier`. Working selectors:

| Field | CSS Selectors (try in order) | Notes |
|-------|------------------------------|-------|
| Email | `input[name="identifier"]`, `input[type="text"]`, `input[autocomplete="username"]` | May need 1-3s delay. The new Google login page uses `input[type="text"]` with `name="identifier"`, NOT `input[type="email"]` |
| Password | `input[name="Passwd"]`, `input[type="password"]`, `input[autocomplete="current-password"]` | Appears after email is submitted. A hidden `input[name="hiddenPassword"]` also exists before the real field loads |

**Pitfalls:**
- `input[type="email"]` no longer exists on the new Google login page (2025+). Use `input[type="text"]` as fallback.
- The password field may lag 2-5 seconds after pressing Enter on the email field. Wait for visibility, not just presence.
- Google may insert a reCAPTCHA challenge between email and password fields. If CAPTCHA appears, automation has been detected — switch to OAuth API approach (see below).
- `send_keys` may fail with "element not interactable" — use `execute_script` to set value and dispatch an `Event('input')`.

```python
# Multi-selector fallback pattern:
email_selectors = [
    'input[type="email"]',
    'input[type="text"]',
    'input[name="identifier"]',
    'input[autocomplete="username"]',
]
email_el = None
for sel in email_selectors:
    el = driver.find_elements(By.CSS_SELECTOR, sel)
    if el and el[0].is_displayed():
        email_el = el[0]
        break
```

### Rejected Page Recovery

Hit `v3/signin/rejected` → click "Try again" button → returns to identifier page → re-enter email + password. If rejected again with the same password, credentials are wrong or 2FA is needed.

### Cookie Export/Import

```python
# Save
import pickle
with open("cookies.pkl", "wb") as f:
    pickle.dump(driver.get_cookies(), f)

# Load — MUST navigate to domain first!
driver.get("https://www.blogger.com")
time.sleep(2)
with open("cookies.pkl", "rb") as f:
    for c in pickle.load(f):
        try:
            driver.add_cookie(c)
        except:
            pass
```

**Pitfall:** `add_cookie` before navigating to the domain raises `InvalidCookieDomainException`.

### Blogger Editor: Contenteditable Fields

The editor at `/blog/post/edit/{blog_id}` uses `<div contenteditable="true">` — use `execute_script` to set `textContent`, not `send_keys`:

```python
editables = driver.find_elements(By.CSS_SELECTOR, '[contenteditable="true"]')
if len(editables) >= 2:
    driver.execute_script("arguments[0].textContent = arguments[1];", editables[0], title)
    driver.execute_script("arguments[0].textContent = arguments[1];", editables[1], html_text)
```

## Pitfalls
- `handle_path` in Caddy strips the matched prefix — use `handle` instead for file serving
- The `select-wrapper` dropdown has no search input; type directly into the contenteditable country field to filter
- Phone number auto-detection overrides country selection — set the number WITH country prefix (e.g., "+82 432027773")
- `inputmode="decimal"` prevents typing "+" character — use JS `textContent` to set value
- The `//button[contains(.,'PHONE')]` XPath works ('.' uses all descendant text), but `contains(text(),'PHONE')` fails when text is in child spans
- CSS text-transform: uppercase makes text LOOK uppercase but DOM text is lowercase — use translate() in XPath or match both cases
- **Chrome crash corrupts user-data-dir** — After Selenium crash/abort (SessionNotCreatedException, segfault, etc.), the Chrome user data directory can become corrupted and prevent future sessions. Clear it before retrying: `rm -rf /path/to/chrome-data`
- **Selenium installed in wrong venv** — Check `pip3 show selenium 2>/dev/null || python3 -m pip show selenium` to locate the venv. Run scripts using that venv's Python: `/path/to/venv/bin/python3 script.py`
- **Matching country name requires exact text** — Telegram Web uses the English country name in dropdown (`Australia`, not `South Korea`). Match the country dropdown selection to the phone number prefix. If one fails ("Invalid phone number"), change both the selection and prefix together.
- **Verification codes expire in 3-5 minutes** — Always use the most recent code. If a code fails with "Invalid code", ask the user for a fresh one and re-run.
- **"We have sent you a message in Telegram with the code"** means the code was sent to the Telegram app on the phone, NOT via SMS. The user must check Telegram on their device to find the code.
- **Hidden input ≠ visible digit boxes** — Setting the hidden input's value via native setter does NOT update the React state of the digit boxes. Always use proper JS events (`InputEvent`, `KeyboardEvent`) on each digit box, or use the clipboard paste approach on the hidden input.
- **Code entered but not submitted** — After JS filling digit boxes, you must explicitly trigger submission (Enter key on hidden input or form submit). Auto-submit on 5th digit only fires with real keyboard events.
- **Digit boxes can't be clicked** — The hidden `<input>` overlay catches Selenium `.click()`. Use `execute_script()` to set `textContent` + dispatch events directly.
- **Telegram Web K class suffix changes** — CSS class names include randomized suffixes (e.g. `_digit_87tyg_33`, `_input_87tyg_11`). Always use partial selectors like `[class*="_digit_"]`.
- **QR code not scannable from full-page screenshot** — Crop the QR area with ImageMagick `convert` before sending. The full page screenshot is too small for phone scanning.
- **User can't see QR image** — Provide the decoded `tg://login?token=XXXXX` URL as a clickable link. Tapping it on mobile opens Telegram and completes login.
- **QR code is one-time per browser session** — Keep the Selenium browser running while user scans. Restarting the browser invalidates the QR.
- **Google login repeatedly fails/times out in headless Chrome.** Even with `--headless=new` and custom user-agents, Google's bot detection is highly effective. Always assume direct Google login from a headless server will be blocked. Prefer OAuth APIs or manual login with cookie export.

## References
- `references/telegram-web-phone-login.md` — full phone login flow for Telegram Web
- `references/blogger-oauth-setup.md` — Google Blogger OAuth setup for headless servers
- `references/dropshipping-supplier-signup-guide.md` — Dropshipping supplier signup patterns and pitfalls (hCaptcha, Vue.js forms)

- `references/blogger-oauth-setup.md` — Google Blogger OAuth setup for headless servers
- `references/dropshipping-supplier-signup-guide.md` — Dropshipping supplier signup patterns and pitfalls (hCaptcha, Vue.js forms)
