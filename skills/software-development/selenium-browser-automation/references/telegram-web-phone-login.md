# Telegram Web Phone Login Flow

Complete flow for logging into Telegram Web via phone number using Selenium.

## Page Structure (Telegram Web "K" version)

### QR Login Page
- Title: "Log in by QR Code"
- Button: `<button><span class="i18n">Log in by phone number</span></button>`
- XPath selector: `//button[contains(.,'PHONE NUMBER')]` (DOM text is lowercase, CSS `text-transform: uppercase`)

### Phone Login Page
Once "Log in by phone number" is clicked:

```
┌──────────────────────────────────┐
│  Sign in to Telegram             │
│  Country: [Germany ▼]            │  ← div.input-select .input-field-input (contenteditable)
│  Phone: [+49 ___ ___ ___]        │  ← div.input-field-phone .input-field-input (contenteditable)
│  [NEXT]                          │
│  Log in by QR Code               │
│  Log in by passkey               │
└──────────────────────────────────┘
```

### Country Selector Dropdown
```html
<div class="select-wrapper z-depth-3 hide">  <!-- 'hide' class removed when open -->
  <ul>
    <li dir="auto">
      <span class="i18n" data-default-name="South Korea">South Korea</span>
      <span class="phone-code">+82</span>
    </li>
  </ul>
</div>
```
- Opened by clicking the country `div.input-field-input`
- **No search/input field** inside dropdown — just a scrollable `<ul>`
- Filter by typing directly into the country `div[contenteditable]` (it auto-filters as you type)

## Login Script Template

```python
# 1. Open web.telegram.org/k/ with English locale
# 2. Detect login page: check for "Sign in" or "phone number" in body text
# 3. Click phone login button:
driver.find_element(By.XPATH, "//button[contains(.,'PHONE NUMBER')]").click()
# 4. Change country (if needed):
country_div = driver.find_element(By.CSS_SELECTOR, "div.input-select div.input-field-input")
country_div.click()
time.sleep(2)
# Find in dropdown via JS:
items = driver.find_elements(By.XPATH, "//li[contains(.,'Target Country')]")
for item in items:
    if item.is_displayed():
        driver.execute_script("arguments[0].click();", item)
# 5. Enter phone number with country prefix:
phone = driver.find_element(By.CSS_SELECTOR, "div.input-field-phone div.input-field-input")
driver.execute_script("""
    arguments[0].textContent = '';
    arguments[0].innerHTML = '';
    arguments[0].textContent = arguments[1];
    arguments[0].dispatchEvent(new Event('input', {bubbles: true}));
"""", phone, "+82 432027773")  # prefix + number (match country dropdown!)
# For Australia prefix: "+61 432027773" + change country to Australia
# 6. Click NEXT:
driver.find_element(By.XPATH, "//button[contains(.,'Next')]").click()
# 7. Enter verification code → Telegram sends 5-digit code to phone (SMS or Telegram in-app message)
# 8. Handle code input (React-based digit boxes — see Verification Code Entry section below)
# 9. Wait for chat-list to appear (login success)
# 9. Navigate to target channel: driver.get("https://web.telegram.org/k/#@channel")
# 10. Find file input, upload file
fi = driver.find_element(By.CSS_SELECTOR, "input[type='file']")
fi.send_keys("/path/to/video.mp4")
```

## Verification Code Entry

Telegram Web K uses a **React-based verification code input** with two layers:

```
Layer 1 (top, intercepts clicks): <input class="_input_87tyg_11" inputmode="numeric" autocomplete="one-time-code">
Layer 2 (visible, styled boxes):    <div class="_digit_87tyg_33 _active_87tyg_48">1</div> × 5
```

The hidden input catches mouse clicks — Selenium `.click()` on digit boxes raises `ElementClickInterceptedException`.

### Step-by-step Code Entry

```python
tg_code = "11235"  # 5-digit code from phone

# fill_digit_boxes.js:
driver.execute_script("""
    var code = arguments[0];
    var digits = code.split('');
    var boxes = document.querySelectorAll('div[class*="_digit_"]');

    if (boxes && boxes.length >= 5) {
        for (var i = 0; i < digits.length && i < boxes.length; i++) {
            boxes[i].textContent = digits[i];
            boxes[i].dispatchEvent(new InputEvent('input', {
                bubbles: true, data: digits[i], inputType: 'insertText'
            }));
            boxes[i].dispatchEvent(new Event('change', {bubbles: true}));
            boxes[i].dispatchEvent(new KeyboardEvent('keydown', {
                key: digits[i], code: 'Digit'+digits[i], bubbles: true
            }));
            boxes[i].dispatchEvent(new KeyboardEvent('keyup', {
                key: digits[i], code: 'Digit'+digits[i], bubbles: true
            }));
        }
        return 'filled_' + boxes.length + '_boxes';
    }
    return 'no_boxes_found';
""", tg_code)
```

### Clipboard Paste Fallback

If digit box selectors fail (CSS class name change), paste into the hidden input:

```python
driver.execute_script("""
    var input = document.querySelector('input._input_87tyg_11, input[autocomplete="one-time-code"]');
    if (input) {
        var dt = new DataTransfer();
        dt.setData('text/plain', arguments[0]);
        var pe = new ClipboardEvent('paste', {
            bubbles: true, cancelable: true, clipboardData: dt
        });
        input.focus();
        input.dispatchEvent(pe);
        return 'paste_done';
    }
    return 'no_input';
""", tg_code)
```

### Submitting the Code

Telegram Web auto-submits on the 5th digit in normal usage. For programmatic entry, trigger submission explicitly:

```python
driver.execute_script("""
    var input = document.querySelector('input._input_87tyg_11, input[autocomplete="one-time-code"]');
    if (input) {
        input.dispatchEvent(new KeyboardEvent('keydown', {
            key: 'Enter', code: 'Enter', bubbles: true, cancelable: true
        }));
        var form = input.closest('form');
        if (form) form.dispatchEvent(new Event('submit', {bubbles: true, cancelable: true}));
    }

    // Also try any submit/verify button
    var buttons = document.querySelectorAll('button');
    for (var i = 0; i < buttons.length; i++) {
        var text = (buttons[i].textContent || '').toLowerCase();
        if (['next', 'submit', 'verify', 'confirm', 'continue', 'log in'].some(
            t => text.indexOf(t) >= 0)) {
            buttons[i].click();
            break;
        }
    }
""")
```

### What NOT to do

Do NOT use the native value setter approach on the hidden input — it sets the backing value but **does not update the visible digit boxes**, leaving the UI stuck with empty boxes and triggering a false "Invalid code" error:

```python
# ❌ WRONG — leaves digit boxes empty:
nativeSetter = Object.getOwnPropertyDescriptor(
    window.HTMLInputElement.prototype, 'value'
).set;
nativeSetter.call(input, code);
```

### Waiting for Login After Code Entry

Poll for chat elements to appear:

```python
def wait_for_login(driver, timeout_min=15):
    for i in range(timeout_min * 60 // 3):
        time.sleep(3)
        chats = driver.find_elements(By.CSS_SELECTOR, "div[class*='chat']")
        if len(chats) > 5:
            return True  # logged in
    return False
```

## QR Code Login (Alternative Path)

When phone login fails (code not received via Telegram message / SMS), use QR code login instead. The QR code is one-time and browser-session-scoped — the Selenium browser must stay running while the user scans.

### Capturing a Clean QR Code Image

The QR code renders as an HTML `<canvas>`. Wait until it has actual pixel content:

```python
for i in range(30):
    has_qr = driver.execute_script("""
        var canvases = document.querySelectorAll('canvas');
        for (var i = 0; i < canvases.length; i++) {
            var ctx = canvases[i].getContext && canvases[i].getContext('2d');
            if (ctx) {
                var data = ctx.getImageData(0, 0, 10, 10).data;
                for (var j = 0; j < data.length; j += 4) {
                    if (data[j] < 200) return canvases[i].getBoundingClientRect();
                }
            }
        }
        return null;
    """)
    if has_qr:
        time.sleep(2)
        driver.save_screenshot("full_page.png")
        break
    time.sleep(2)
```

### Cropping + Verifying the QR Code

Use ImageMagick `convert` to crop, then zbarimg to verify:

```bash
convert full_page.png -crop 280x280+260+120 qr_cropped.png
zbarimg qr_cropped.png
# Expected: QR-Code:tg://login?token=XXXXX
```

### Delivering to the User

1. **Send image**: `send_message` with `MEDIA:/path/to/qr_cropped.png`
2. **Send tg:// link**: The decoded token URL opens Telegram directly on mobile
3. User can also use **Telegram app → Settings → Devices → Link Desktop Device**

### Keeping the Browser Alive

```python
for i in range(5 * 60 // 3):
    time.sleep(3)
    chats = driver.find_elements(By.CSS_SELECTOR, "div[class*='chat']")
    if len(chats) > 5:
        break  # logged in!
```

## Error: "We have sent you a message in Telegram with the code"

When the verification page shows this text, the code was sent **to the Telegram app** (not SMS). The user must check Telegram on their phone for the code. This message does NOT mean the automation is broken — it's the normal flow for accounts that have an active Telegram session on the phone.

## Known Issues & Fixes

| Issue | Fix |
|---|---|
| Button text appears uppercase but DOM is lowercase | Use `contains(.,'phone')` not `contains(text(),'PHONE')` |
| `inputmode="decimal"` blocks "+" character | Use JS `textContent` to set value directly |
| Phone auto-detection overrides country | Include country prefix in the number: "+82 432027773" |
| `el.click()` intercepted by dropdown overlay | Use `driver.execute_script("arguments[0].click()", el)` |
| Contenteditable div not updating | Dispatch `new Event('input', {bubbles: true})` after setting text |
| Dropdown li click doesn't trigger selection | Dispatch mousedown+click events via JS |
| `--lang=ko-KR` causes Korean text | Use `--lang=en` and match English text |
| Screenshot is 5KB (blank page) | Check Xvfb is running, add `--enable-unsafe-swiftshader` |
| Session state persists in chrome-data | Delete chrome-data directory for fresh start |
| Chrome crash corrupts session | rm -rf chrome-data/ then rerun |
| Wrong venv: ModuleNotFoundError | Use /path/to/venv/bin/python3 not just python3 |
| Country & prefix mismatch | Always select the matching country in dropdown AND set matching prefix in number (+82 for Korea, +61 for Australia, etc.) |
| `--enable-unsafe-swiftshader` crashes Chrome 148+ | Remove this flag. Xvfb provides the display. |
| **Hidden input intercepts digit box clicks** | Use `driver.execute_script()` to set `textContent` + dispatch events on each digit div. Selenium `.click()` raises `ElementClickInterceptedException` because the `<input>` overlay catches it. |
| **QR code not appearing in screenshot** | Wait for canvas pixel content (check non-white pixels via JS), not just page load |
| **zbarimg can't decode full-page screenshot** | Crop the QR area first with ImageMagick `convert` using approximate coordinates |
| **User can't see QR image** | Provide `tg://login?token=XXXXX` link instead — tapping on phone opens Telegram |
| **QR is one-time per browser session** | Keep the Selenium browser running while user scans; do NOT restart or reload |
| **QR timeout after 5 minutes** | Default QR timeout before auto-switching to phone login. Increase if user needs more time |
| **Randomized class suffixes (Telegram Web K)** | Class names include random suffix like `_87tyg_`. Always match with `[class*=\"...\"]` partial selectors |
| **send_keys() to digit box causes ElementClickInterceptedException** | Use JS `textContent` + events on each digit div directly |
| **Hidden input native setter doesn't update React digit boxes** | Never use `Object.getOwnPropertyDescriptor(...value...).set` — it leaves digit boxes empty |
| **Code shows in hidden input but digit boxes are empty** | JS native setter approach failed. Use clipboard paste event (`ClipboardEvent('paste')` + `DataTransfer`) on the hidden input instead |
| **Code entered but not submitted** | After JS fill, explicitly trigger Enter on the hidden input or find a submit button |
| **Codes expire in 3-5 minutes** | Always request a fresh code if "Invalid code" appears. Don't retry expired codes |
| **"We have sent you a message in Telegram with the code"** | Code was sent to the Telegram app on the phone, NOT via SMS. User must check their Telegram app |
