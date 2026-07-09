# Telegram Channel Upload (Large Files)

USADISK-downloaded videos can be uploaded to Telegram channels as a downstream destination in addition to (or instead of) Dailymotion.

## Target Channel

- **@ktvmovie** (ID: `-1002239234967`) — Korean TV drama channel linked to ontvkorea.com
- Bot is already a member/admin of this channel

## Bot API Limitations

### 50MB File Upload Limit

Telegram Bot API has a hard **50MB limit** for file uploads (`sendVideo`, `sendDocument`, etc.):

| Method | Limit | Error |
|--------|-------|-------|
| Direct multipart upload | 50MB | `413 Request Entity Too Large` |
| URL-based (`sendVideo` with URL param) | ~50MB (timeout-dependent) | `400 failed to get HTTP URL content` |
| File ID (already on Telegram) | Unlimited | — |

### Testing the Bot API

```bash
BOT="8812154291:AAEb8wKT8yFcEBrpnxFedw6Qd9hG8xmgudY"
CHANNEL="-1002239234967"

# Send message
curl -s "https://api.telegram.org/bot$BOT/sendMessage" \
  -d "chat_id=$CHANNEL" -d "text=Test"

# Send small video via URL
curl -s "https://api.telegram.org/bot$BOT/sendVideo" \
  -F "chat_id=$CHANNEL" \
  -F "video=https://example.com/small.mp4" \
  -F "caption=Title" \
  -F "supports_streaming=true"

# Upload from file (FAILS for >50MB)
curl -s "https://api.telegram.org/bot$BOT/sendVideo" \
  -F "chat_id=$CHANNEL" \
  -F "video=@/path/to/video.mp4" \
  -F "caption=Title"
```

## Solution A: Telethon (MTProto)

For files >50MB, use Telethon (MTProto protocol) which supports up to 2GB:

```python
from telethon import TelegramClient

# Requires api_id and api_hash from https://my.telegram.org
client = TelegramClient('session', api_id, api_hash)
await client.start(bot_token='BOT_TOKEN')

# Upload to channel
channel = await client.get_entity('https://t.me/ktvmovie')
await client.send_file(channel, '/path/to/video.mp4',
    caption='Title',
    supports_streaming=True)
```

### Getting API Credentials
1. Go to https://my.telegram.org/apps
2. Create application → get `api_id` and `api_hash`
3. Bot token: `8812154291:AAEb8wKT8yFcEBrpnxFedw6Qd9hG8xmgudY`

## Solution B: Selenium + 가상 Windows 환경 (Browser Automation)

When api_id/api_hash are unavailable or the user prefers not to share Telegram credentials, use Selenium with Chrome to automate **web.telegram.org** — this works like a normal user uploading through the web interface and handles files up to **2GB** (Telegram Web's limit).

### Architecture

```
Xvfb (:99, 1600×900)
  └── Chrome 148 (Windows 10 User-Agent)
        └── web.telegram.org/k/
              ├── QR code login (preferred)
              │     → User scans QR with phone: Settings → Devices → Link Desktop
              └── Phone login (fallback)
                    → User provides phone → SMS code → enter code via script
```

### Environment Setup

```bash
# 1. Dependencies
apt-get install -y xvfb fonts-noto-cjk
pip3 install selenium

# 2. Google Chrome (for Selenium WebDriver)
wget -q -O /tmp/chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
dpkg -i /tmp/chrome.deb || apt-get install -f -y

# 3. Chromedriver (auto-managed by Selenium 4.15+)
# Selenium Manager handles this automatically
```

### Windows 10 Emulation

Key Chrome options:

```python
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

opts = Options()
opts.add_argument("--no-sandbox")
opts.add_argument("--disable-dev-shm-usage")
opts.add_argument("--disable-gpu")
opts.add_argument("--window-size=1600,900")
opts.add_argument("--lang=ko-KR")
opts.add_argument("--enable-unsafe-swiftshader")
opts.add_argument("--disable-blink-features=AutomationControlled")
opts.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/148.0.0.0 Safari/537.36")
opts.add_experimental_option("excludeSwitches", ["enable-automation"])
opts.add_experimental_option("useAutomationExtension", False)
opts.add_argument(f"--user-data-dir={SESSION_DIR}/chrome-data")

driver = webdriver.Chrome(options=opts)
# Extra CDP override for Windows platform spoofing
driver.execute_cdp_cmd("Network.setUserAgentOverride", {
    "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 ...",
    "platform": "Win32",
})
```

### Login Detection — CRITICAL

❌ **DON'T** check if "login" is in the URL — `web.telegram.org/k/` never contains "login":
```python
# BROKEN: URL is always https://web.telegram.org/k/ whether logged in or not
if "login" not in driver.current_url:  # always True!
    # proceed without actually being logged in
```

✅ **DO** check for DOM elements:
```python
from selenium.webdriver.common.by import By

def is_logged_in(driver):
    try:
        # Auth elements present = not logged in
        auth = driver.find_elements(By.CSS_SELECTOR,
            "canvas, input[name='phone'], div[class*='auth'], div[class*='Auth']")
        if auth:
            return False
        # Chat list present = logged in
        chats = driver.find_elements(By.CSS_SELECTOR,
            "div[class*='chat-list'], div[class*='ChatList'], div[class*='chats']")
        return len(chats) > 0
    except:
        return False
```

### Full Upload Flow

```python
# 1. Open web.telegram.org/k/
driver.get("https://web.telegram.org/k/")
time.sleep(8)

# 2. Wait for QR code to appear, take screenshot
login_elements = driver.find_elements(By.CSS_SELECTOR,
    "canvas, input[name='phone'], div.auth, div[class*='Auth']")
if login_elements:
    driver.save_screenshot("qr_login.png")  # Send to user for scanning
    # Wait (up to 15 min) until is_logged_in() returns True

# 3. Navigate to channel
driver.get(f"https://web.telegram.org/k/#@{CHANNEL}")
time.sleep(6)

# 4. Click message area
msg_area = driver.find_element(By.CSS_SELECTOR,
    "div[contenteditable='true'], div[class*='input-message']")
msg_area.click()

# 5. Click attach button (try multiple selectors)
for sel in [
    "button[title*='Attach'], button[aria-label*='Attach']",
    "i[class*='attach'], span[class*='attach']",
    "//button[contains(@class,'attach') or contains(@aria-label,'Attach')]"
]:
    try:
        el = driver.find_element(By.CSS_SELECTOR
            if not sel.startswith("//") else By.XPATH, sel)
        driver.execute_script("arguments[0].click();", el)
        break
    except:
        continue

# 6. Find file input and send video
time.sleep(2)
fi = driver.find_element(By.CSS_SELECTOR, "input[type='file']")
fi.send_keys("/path/to/video.mp4")

# 7. Wait for upload and click send
for i in range(300):  # 25 min max
    time.sleep(5)
    try:
        send_btn = driver.find_element(By.CSS_SELECTOR,
            "button[class*='send'], button[aria-label*='Send']")
        if send_btn.is_enabled():
            send_btn.click()
            break
    except:
        pass
```

### Attach Button Selectors (Telegram K Version)

The web.telegram.org K version uses these element patterns for the attach/file button:

| Selector | Priority | Notes |
|----------|----------|-------|
| `button[title*='Attach'], button[aria-label*='Attach']` | 1st | Standard attribute matcher |
| `i[class*='attach'], span[class*='attach']` | 2nd | Icon-based matchers |
| `div[class*='attach'] button, div[class*='attach'] i` | 3rd | Parent div traversal |
| `//button[contains(@class,'attach') or contains(@aria-label,'Attach')]` | 4th | XPath broad match |

Most reliable: XPath with `contains()` for multi-attribute matching. Always use `execute_script("arguments[0].click();", el)` rather than `.click()` to avoid intercepted-click errors.

### Pitfalls

1. **Login detection by URL doesn't work** — `web.telegram.org/k/` is the URL whether logged in or out. Always check DOM elements (auth form vs chat list).
2. **Xvfb must be started before Chrome** — Use `pkill -f "Xvfb :99"` first to kill stale instances, then start fresh.
3. **Korean fonts needed** — Install `fonts-noto-cjk` for proper Korean text rendering in screenshots.
4. **`handle_path` strips prefix** — When serving files via Caddy for Telegram URL uploads, use `handle` (not `handle_path`). `handle_path /path*` strips the matched prefix before passing to file_server. With a file at `/var/www/privseai/tg-upload.mp4` and URL `/tg-upload.mp4`, `handle_path` strips it to `/.mp4` → 404. Use `handle` to preserve full path.
5. **Caddy reload after config change** — Always run `caddy reload --config /etc/caddy/Caddyfile` and verify with `curl -sI https://domain/path`.
6. **Python environment for background processes** — Selenium is installed in `/root/ott-project/venv/`, NOT system python. When running background processes, use `../venv/bin/python3` explicitly.
7. **--enable-unsafe-swiftshader** — Required for Chrome headless/Virtual display rendering. Without it, WebGL errors cause rendering failures.
8. **Telegram Web K version updates** — The DOM structure changes periodically. If selectors stop matching, inspect the page and update accordingly.

### Script Template

Full upload script at: `/root/telegram_upload/uploader.py`

The script handles:
- Windows 10 Chrome emulation with CDP platform override
- QR code login with 15-min timeout
- Channel navigation via `https://web.telegram.org/k/#@{CHANNEL}`
- Attach button auto-detection (multi-strategy selector fallback)
- File input detection with 20-attempt retry
- Upload progress monitoring with send button click
- Screenshot logging at each stage

Usage:
```bash
export DISPLAY=:99
/root/ott-project/venv/bin/python3 -u /root/telegram_upload/uploader.py 2>&1
```

## Alternative: Split & Upload

If neither Telethon nor Selenium is available:
1. Split MP4 into <50MB chunks using ffmpeg
2. Upload each chunk separately
3. Use playlist/album in channel

Not recommended for drama episodes — breaks seamless viewing.

## Caddy File Serving (for URL-based testing)

When testing Bot API URL uploads, serve the file via Caddy:

```caddy
# Use `handle` NOT `handle_path` for specific file serving
handle /tg-upload* {
    root * /var/www/privseai
    file_server
}
```

**⚠️ CRITICAL: `handle_path` vs `handle`**

- `handle_path /path*` — Matches prefix AND **strips** the matched prefix from the request path before passing to the handler. If file is at `/var/www/privseai/tg-upload.mp4` and URL is `/tg-upload.mp4`, after stripping you get `/.mp4` → 404.
- `handle /path*` — Matches prefix but does NOT strip it. The full path is preserved for `file_server`.

Always use `handle` (not `handle_path`) when serving a static file at a specific path.
