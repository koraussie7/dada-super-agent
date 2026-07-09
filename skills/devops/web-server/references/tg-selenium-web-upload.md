# Telegram Large File Upload via Selenium + Virtual Display

## Problem

Telegram Bot API limits direct file uploads to **50 MB** (both multipart and URL-send). Files over 50MB (e.g., 1.6GB drama videos) cannot be uploaded via Bot API.

## Solution

Use **Selenium + Chrome + Xvfb (virtual display)** to automate **web.telegram.org/k/** — the web client has no file-size limit for regular user accounts.

## Architecture

```
Linux Server
  ├── Xvfb :99          ← virtual display (headless framebuffer)
  ├── Chrome (Win10 UA) ← browser automation
  ├── web.telegram.org  ← login via QR code scan
  └── File upload        ← send_keys() on <input type='file'>
```

## Setup

### 1. Install Selenium + Chrome + Chromedriver

```bash
pip3 install selenium
apt-get install -y xvfb fonts-noto-cjk fonts-noto-color-emoji fonts-liberation
```

Install Google Chrome (not the snap chromium-browser):
```bash
wget -q -O /tmp/chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
dpkg -i /tmp/chrome.deb
apt-get install -f -y
```

Get matching Chromedriver from Chrome-for-Testing:
```bash
CHROME_VER=$(google-chrome --version | grep -oP '\d+\.\d+\.\d+\.\d+')
wget -q -O /tmp/chromedriver.zip \
  "https://storage.googleapis.com/chrome-for-testing-public/$CHROME_VER/linux64/chromedriver-linux64.zip"
unzip -o /tmp/chromedriver.zip -d /tmp/
cp /tmp/chromedriver-linux64/chromedriver /usr/local/bin/
chmod +x /usr/local/bin/chromedriver
```

### 2. Start Virtual Display

```bash
Xvfb :99 -screen 0 1920x1080x24 -ac -nolisten tcp &
export DISPLAY=:99
```

### 3. Chrome Options for Linux Server

```python
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

opts = Options()
opts.add_argument("--no-sandbox")
opts.add_argument("--disable-dev-shm-usage")
opts.add_argument("--disable-gpu")
opts.add_argument("--window-size=1600,900")
opts.add_argument("--lang=ko-KR")
opts.add_argument("--enable-unsafe-swiftshader")  # WebGL fallback
opts.add_argument("--user-data-dir=/path/to/session")  # persist login
opts.add_argument("--disable-blink-features=AutomationControlled")
opts.add_experimental_option("excludeSwitches", ["enable-automation"])

# Windows User-Agent override
WIN_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36"
opts.add_argument(f"user-agent={WIN_UA}")

driver = webdriver.Chrome(options=opts)
driver.execute_cdp_cmd("Network.setUserAgentOverride", {
    "userAgent": WIN_UA, "platform": "Win32"
})
```

### 4. Telegram Web Login Flow

1. Navigate to `https://web.telegram.org/k/`
2. Take a screenshot of the QR code
3. User scans QR via Telegram phone app (Settings → Devices → Link Desktop Device)
4. Poll DOM/URL to detect login: look for `.chat-list` elements or URL that doesn't contain "login"

```python
for i in range(300):  # 25 min timeout
    time.sleep(5)
    url = driver.current_url
    chats = driver.find_elements(By.CSS_SELECTOR, "div[class*='chat-list']")
    if chats or ('login' not in url.lower()):
        break
```

### 5. Phone Login (Code Verification Page)

When QR scan is not possible or the session expired, fall back to phone number login. The code verification page has a distinct structure:

**Page structure:**
- 5 digit boxes (`div._digit_87tyg_33`) — the visible input fields
- A hidden backing input (`input._input_87tyg_11` with `inputmode="numeric"`) — overlays the digit boxes
- Text: "We have sent you a message in Telegram with the code."

**Key finding:** The hidden input is LAYERED OVER the digit boxes. Selenium `.click()` on digit boxes fails with `ElementClickInterceptedException`. Use JS exclusively.

**Filling digit boxes (reliable approach):**

```python
driver.execute_script("""
    var code = arguments[0];
    var digits = code.split('');

    // Find the digit boxes
    var boxes = document.querySelectorAll('div[class*="_digit_"]');

    for (var i = 0; i < digits.length && i < boxes.length; i++) {
        boxes[i].dispatchEvent(new FocusEvent('focus', {bubbles: true}));
        boxes[i].textContent = digits[i];

        boxes[i].dispatchEvent(new InputEvent('input', {
            bubbles: true, cancelable: true,
            data: digits[i], inputType: 'insertText'
        }));
        boxes[i].dispatchEvent(new Event('change', {bubbles: true}));
        boxes[i].dispatchEvent(new KeyboardEvent('keydown', {
            key: digits[i], code: 'Digit'+digits[i],
            bubbles: true, cancelable: true
        }));
        boxes[i].dispatchEvent(new KeyboardEvent('keyup', {
            key: digits[i], code: 'Digit'+digits[i],
            bubbles: true, cancelable: true
        }));
    }

    // Also update the hidden backing input
    var hiddenInput = document.querySelector('input._input_87tyg_11, input[autocomplete="one-time-code"]');
    if (hiddenInput) {
        var dt = new DataTransfer();
        dt.setData('text/plain', code);
        var pe = new ClipboardEvent('paste', {bubbles:true, cancelable:true, clipboardData: dt});
        hiddenInput.focus();
        hiddenInput.dispatchEvent(pe);
    }
    return 'filled_' + boxes.length + '_boxes';
""", tg_code)
```

**Submitting the code after filling:**

Telegram Web K does NOT auto-submit when digits are filled via JS. Explicitly dispatch Enter on the hidden input:

```python
driver.execute_script("""
    var hiddenInput = document.querySelector('input._input_87tyg_11, input[autocomplete="one-time-code"]');
    if (hiddenInput) {
        hiddenInput.dispatchEvent(new KeyboardEvent('keydown', {
            key: 'Enter', code: 'Enter', bubbles: true, cancelable: true
        }));
        var form = hiddenInput.closest('form');
        if (form) {
            form.dispatchEvent(new Event('submit', {bubbles: true, cancelable: true}));
        }
    }
    // Fallback: click any Next/primary button
    var buttons = document.querySelectorAll('button');
    for (var i = 0; i < buttons.length; i++) {
        var text = (buttons[i].textContent || '').toLowerCase();
        if (text.indexOf('next') >= 0 || text.indexOf('verify') >= 0 || text.indexOf('log in') >= 0) {
            buttons[i].click(); break;
        }
    }
""", tg_code)
```

**Pitfall: `force_sms` is deprecated.** Telethon's `send_code_request(phone, force_sms=True)` no longer works. Codes for recurring logins are sent as Telegram messages, not SMS. The page shows "We have sent you a message in Telegram with the code" with NO option to switch to SMS.

**Page state detection logic quirks:**

When using a saved user-data-dir, the page may jump directly to the Code page. Capture `page_text` AFTER each navigation action, not once at startup:

```python
# BAD — page_text captured once at startup:
page_text = driver.find_element(By.TAG_NAME, "body").text[:500]
if "code" in page_text.lower() and "sent" in page_text.lower():  # ❌ checks OLD text
    enter_code(tg_code)

# GOOD — re-capture after navigation:
time.sleep(3)
page_text = driver.find_element(By.TAG_NAME, "body").text[:500]
if "code" in page_text.lower() and "sent" in page_text.lower():  # ✅ current page
    enter_code(tg_code)
```

### 5. Navigate to Channel & Upload

```python
driver.get("https://web.telegram.org/k/#@ktvmovie")
time.sleep(5)

# Attach file — try multiple selectors
for by, sel in [
    (By.CSS_SELECTOR, "button[title*='Attach']"),
    (By.XPATH, "//button[contains(@class,'attach')]"),
]:
    try:
        driver.find_element(by, sel).click()
        break
    except:
        continue

# Send file path to <input type='file'>
file_input = driver.find_element(By.CSS_SELECTOR, "input[type='file']")
file_input.send_keys("/path/to/video.mp4")

# Wait for upload + send button
for i in range(240):  # 20 min for large files
    time.sleep(5)
    try:
        send_btn = driver.find_element(By.CSS_SELECTOR, "button[class*='send']")
        if send_btn.is_enabled():
            send_btn.click()
            break
    except:
        pass
```

## Important Flags

| Flag | Purpose |
|------|---------|
| `--no-sandbox` | Required when running as root |
| `--disable-dev-shm-usage` | Avoids /dev/shm exhaustion in containers |
| `--enable-unsafe-swiftshader` | Software WebGL — needed on headless Linux |
| `--disable-blink-features=AutomationControlled` | Hides automation from JS detection |

## Pitfalls

- **Selenium must use the same Python venv** where it was installed (`/root/ott-project/venv/bin/python3` in this setup)
- **Chrome snap (`chromium-browser`) does NOT work** — it's a snap wrapper that fails on headless servers. Install `.deb` directly from Google.
- **`handle_path` vs `handle` in Caddy**: When serving files via URL for Bot API, use `handle /filename*` (not `handle_path`). `handle_path` strips the matched prefix, so `/tg-upload.mp4` becomes `.mp4` to the handler — 404.
- **QR code login** requires user interaction — they must scan from their phone. No way to fully automate this without phone number + SMS code input.
- **User data directory** persists login state — subsequent runs skip the QR step if --user-data-dir is preserved.
- **Font rendering** may look broken without CJK fonts — install `fonts-noto-cjk` for Korean text.
- **Chromedriver version must match Chrome exactly** — use Chrome-for-Testing storage URL.
