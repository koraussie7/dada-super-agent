# Telegram USADISK Upload Setup

## Credentials

- **Phone:** +61432027773
- **API_ID:** 34033840
- **API_HASH:** 1d8861118bf118b65599979bfb3f7e11
- **Session:** ~/.tg_upload_session.session

## Target Channels

1. **@ktvmovie** — Telegram channel (username: ktvmovie, 18 subscribers)
   - Description: "www.ontvkorea.com - The Fastest updating Korean TV Drama Show"
   - Also linked: @KTVshow, @ontvkorea

2. **Korean TV Drama Show Movies Chat** — Telegram group (invite link: `https://t.me/+oZWop0GJnt9jNWRl`)
   - 1 member (the user)
   - Description: www.ontvkorea.com

## Source Files (S3)

- **Remote:** `rustfs:usadisk-videos/` (S3 at localhost:9000)
- **Local mount:** `/mnt/usadisk-s3/` (fuse mount)
- **Total:** 57 MP4 files, ~65 GB total
- **Files over 2GB (need splitting):**
  - 누난_내게_여자야_2_E3_720p.mp4 (2.28GB)
  - 언더커버_셰프_E3_720p.mp4 (2.20GB)
  - 킬잇__스타일_크리에이터_대전쟁_E4_720p.mp4 (2.15GB)
  - 시사쇼_정치다_E2213_720p.mp4 (2.12GB)
  - 유_퀴즈_온_더_블럭_1780480800_720p.mp4 (2.06GB)
  - 더_시즌즈-성시경의_고막남친_E11_720p.mp4 (2.03GB)
  - 신상출시_편스토랑_E325_720p.mp4 (2.02GB)
- **Script:** `/root/scripts/tg_upload.py`

## Upload Script

```python
# /root/scripts/tg_upload.py
# Telethon-based, supports --phone, --caption, --thumb
# Usage: python3 tg_upload.py <video_path> [chat_id] [--caption "..."]
# chat_id defaults to "me" (Saved Messages)
```

## Selenium/Chrome Telegram Web Approach

When Telethon (MTProto) login is blocked by geo-restrictions or rate limiting, use Selenium with headless Chrome + Xvfb to automate Telegram Web login.

### Prerequisites (on server)
```bash
apt-get install -y xvfb chromium-browser chromium-chromedriver
Xvfb :99 -screen 0 1024x768x24 &
export DISPLAY=:99
```

### Telegram Web — Two Versions

| Version | URL | Login Flow |
|---------|-----|-----------|
| K (Kotlin) | `web.telegram.org/k/` | QR first → phone login link at bottom. Canvas QR, React-based |
| A (Angular) | `web.telegram.org/a/` | QR first → "LOG IN BY PHONE NUMBER" button. SVG QR, classic DOM |

**Version A** is easier to automate:
- QR page elements: heading "Log in to Telegram by QR Code", buttons "LOG IN BY PHONE NUMBER", "LOG IN WITH PASSKEY"
- Phone page: country code input `#sign-in-phone-code`, phone input `#sign-in-phone-number`

### Login Flow (Phone Number)

```python
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

opts = webdriver.ChromeOptions()
for a in ['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--window-size=900,900','--lang=en']:
    opts.add_argument(a)
# Session persistence
opts.add_argument('--user-data-dir=/tmp/chrome-tg')

driver = webdriver.Chrome(options=opts)
driver.get('https://web.telegram.org/a/')

# Click phone login button
driver.find_element(By.XPATH, "//button[contains(text(),'PHONE NUMBER')]").click()

# Enter phone number
phone_input = driver.find_element(By.ID, 'sign-in-phone-number')
phone_input.send_keys('61432027773')

# Submit (no Next button — press Enter)
phone_input.send_keys(Keys.RETURN)
```

### Pitfalls

- **Bot detection** — Telegram Web blocks headless Chrome aggressively. Without residential proxies, may get blank page or "browser not supported" dialog. Version A more tolerant than K.
- **Xvfb required** — Headless servers need virtual display (`:99`). Start before Chrome.
- **Telethon vs Selenium** — Session files are NOT interchangeable.
- **No "Next" button on A version** — Form auto-submits on Enter key.
- **QR token not extractable** — Canvas/SVG QR rendering; no `tg://login` link in DOM.
- **Country selector** — Defaults to server IP geolocation. Check before entering number.

## Login History

- Multiple attempts via Vietnam Tailscale exit node (brian-macbookpro, 100.95.132.17)
- Codes expire when new `send_code_request()` is called
- FloodWait triggered after ~5 failed attempts
- Not yet successfully logged in (codes invalid/expired on each attempt)
- Selenium + Chrome + Xvfb attempt: QR code screenshot generated (/tmp/tg_qr_web.png) but user reported QR didn't work
- Telegram Web A version phone login page reached; awaiting number entry
- `browser_back`/`browser_click` for page navigation works but ref IDs may change between snapshots — use JS `querySelector` for reliable element targeting
