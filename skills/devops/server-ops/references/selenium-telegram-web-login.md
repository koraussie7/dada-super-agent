# Selenium + Telegram Web Login (Telethon Fallback)

When Telethon phone login is blocked (SendCodeUnavailableError, flood wait) but you need to upload videos to a Telegram channel from a server, use Selenium with Chrome to log in via Telegram Web.

## Prerequisites

```bash
# Chrome/Chromium
apt install -y chromium-browser || apt install -y chromium

# Python deps
pip install selenium

# Xvfb (virtual display for headless server)
apt install -y xvfb
export DISPLAY=:99
Xvfb :99 -screen 0 1280x720x24 &
```

## Approach A: QR Code (Best — No Phone Needed)

1. Navigate to `https://web.telegram.org/a/` (A version works better than K version with Selenium)
2. Wait for QR code SVG to render
3. Take screenshot: `driver.save_screenshot('/tmp/tg_qr.png')`
4. Send screenshot to user via MEDIA:
   ```
   MEDIA:/tmp/tg_qr.png
   ```
5. User scans QR from Telegram mobile: Settings → Devices → Link Desktop Device
6. After scan, the page auto-navigates to the chat interface → session is active

**Pitfalls:**
- Telegram Web A version renders QR as SVG paths, not a canvas — easier to extract but the user must scan from their phone
- Without residential proxies, Telegram may serve a blank page or CAPTCHA due to bot detection
- The QR code expires after ~60 seconds — regenerate if user misses it
- Some vision models (DeepSeek) can't read images — take a screenshot and send the MEDIA: path directly to the user

## Approach B: Phone Number Login

When QR doesn't work:

1. Navigate to `https://web.telegram.org/a/`
2. Click "LOG IN BY PHONE NUMBER" button
3. Fill in country code + phone number
4. Click "Next" (may auto-submit on enter)
5. Telegram sends code via app notification to your phone
6. Enter the 5-digit code

**Pitfalls:**
- If Selenium can't find the phone number button by text, use JS click:
  ```javascript
  let btn = Array.from(document.querySelectorAll('button'))
    .find(b => b.textContent.includes('PHONE'));
  if(btn) btn.click();
  ```
- The country dropdown is a custom React component — use the input field directly
- The "Next" button may not appear until you type a full phone number
- Telegram Web K version uses canvas-based rendering which is harder for Selenium to interact with — prefer the A version

## Approach C: Session File Transfer (Best for Servers)

The most reliable approach: transfer the Telegram Desktop session from a machine that's already logged in (usually the user's laptop).

### From macOS (Telegram Desktop session folder):

```bash
# Find session folder
# New: ~/Library/Containers/com.telegram.desktop/Data/Library/Application Support/Telegram Desktop/tdata/
# Old: ~/Library/Application Support/Telegram Desktop/tdata/

# Zip it
cd ~/Library/Application\ Support/Telegram\ Desktop/
zip -r ~/Desktop/tdata.zip tdata/

# Send via Telegram, scp, or rsync to the server
```

### Using the session with Telethon:

The tdata folder contains the user's auth keys. Telethon session files are not directly compatible with tdata, but you can:
- Place the tdata folder in the Chrome user data dir and log in via Selenium
- The Chrome profile will auto-authenticate without needing QR or SMS

```python
opts = webdriver.ChromeOptions()
opts.add_argument('--user-data-dir=/tmp/chrome-tg-session')
# Copy the tdata folder into /tmp/chrome-tg-session/Default/ or equivalent
driver = webdriver.Chrome(options=opts)
driver.get('https://web.telegram.org/a/')
# Should auto-login without any prompts
```

## Browser Options for Selenium

```python
from selenium import webdriver

opts = webdriver.ChromeOptions()
for a in [
    '--no-sandbox',
    '--disable-dev-shm-usage',
    '--disable-gpu',
    '--window-size=900,900',
    '--lang=en',
]:
    opts.add_argument(a)
opts.add_argument('--user-data-dir=/tmp/chrome-tg-session')

driver = webdriver.Chrome(options=opts)
driver.get('https://web.telegram.org/a/')
```

## Reference: Element IDs and Snapshots

| Page | Snapshot Structure | Key Refs |
|------|-------------------|----------|
| QR Code (A version) | heading "Log in to Telegram by QR Code" + 2 buttons | @e1 heading, @e2 "PHONE NUMBER", @e3 "PASSKEY" |
| Phone Login (A version) | heading, form, phone input, checkbox, 2 buttons | @e6 phone input, @e5 country selector |
| Phone Login (K version) | country input, phone code input, NEXT button | @e4 country, @e6 phone code, @e2 NEXT |

## When to Use Each Approach

| Scenario | Best Approach | Why |
|----------|--------------|-----|
| User has phone + can scan QR | QR Code (A) | No SMS, no codes |
| User has phone but can't scan | Phone Number | Code sent to Telegram app |
| User has Telegram Desktop logged in on MacBook | Session file transfer | Most reliable, no login prompts |
| User has neither | Create a bot (50MB limit) | Limited but works for small files |
