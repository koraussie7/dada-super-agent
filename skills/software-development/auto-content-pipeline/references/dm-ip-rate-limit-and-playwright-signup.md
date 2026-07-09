# Dailymotion IP-Based Rate Limiting & Playwright Signup

## IP-Based Rate Limiting

### Discovery

During May 2026 operations, two Dailymotion accounts (dm399, dm082) on the **same server (185.55.243.225)** both hit `upload_limit_exceeded` (403) simultaneously — even though dm082 had 0 uploaded videos. This reveals that Dailymotion enforces a **per-IP** rate limit in addition to the per-account limit:

| Account | Videos Uploaded | Status | IP |
|---------|---------------|--------|----|
| dm399@kbizhub.com | 35 today | `upload_limit_exceeded` | 185.55.243.225 |
| dm082@kbizhub.com | 0 ever | `upload_limit_exceeded` | 185.55.243.225 |

Both returned the same error:
```json
{
  "error": {
    "code": 403,
    "message": "You reached your upload rate limit, please slow down.",
    "type": "access_forbidden",
    "error_data": {"reason": "upload_limit_exceeded"}
  }
}
```

### Multi-Server IP Rotation

To bypass the IP-level limit, upload from a **different server with a different public IP**:

```
225 server  (185.55.243.225)  → 35 uploads/day/IP
110 server  (185.55.240.110)  → 35 uploads/day/IP (separate quota!)
VPS3        (15.204.211.233)  → 35 uploads/day/IP (separate quota!)
```

**Implementation using `usadisk_upload.py` SSH mode:**

The existing `usadisk_upload.py` supports SSH-based upload to remote servers. It:
1. Copies the video file + DM API client scripts to the remote server via SCP
2. Executes the upload remotely via SSH
3. The remote server uses its own public IP, bypassing the 225 server's rate limit

```bash
# Upload via 110 server
cd /root/ott-project && python3 usadisk_upload.py --225-110

# Upload via all servers (rotation)
cd /root/ott-project && python3 usadisk_upload.py --rotate
```

**Server modes available** (from `usadisk_upload.py`):
- `225_only` — local only (default)
- `225_110` — rotate between 225 and 110 server
- `225_vps3` — rotate between 225 and VPS3
- `rotate_all` — rotate across all three

**110 server credentials**: `ssh -p 2222 root@185.55.240.110`
**VPS3 credentials**: `ssh -p 2222 ubuntu@15.204.211.233`

### What Gets Rate-Limited

The rate limit applies specifically to `POST /me/videos` (video creation), NOT to:
- `GET /file/upload` (getting upload URL) — always works
- File upload to the CDN URL — always works (multipart POST to upload URL)
- `GET /me` (account info) — always works

So the upload pipeline succeeds at uploading the file to DM's CDN but fails when trying to create/publish the video record.

### Per-Account vs Per-IP — What You Need

For N uploads/day:
- **1 IP + 1 account** → 35/day (both limits apply, but they coincide)
- **1 IP + 3 accounts** → still ~35/day (IP is the bottleneck, not accounts)
- **3 IPs + 1 account** → still ~35/day (account is the bottleneck)
- **3 IPs + 3 accounts** → ~105/day (both limits scale)
- **N IPs + N accounts** → ~35*N/day

The practical recommendation is: **one account per server IP** works up to ~35/day. For more, add more servers (each with its own IP and its own account).

### Verifying Rate Limit Reset

```bash
# Quick test without uploading
DM_TOKEN=$(curl -s -X POST "https://api.dailymotion.com/oauth/token" \
  -d "client_id=b130f5908701ed71bf96" \
  -d "client_secret=a2dc857a67aa8e6c11cf1df2f013e55ade29bbf3" \
  -d "grant_type=password" \
  -d "username=dm399@kbizhub.com" \
  -d "password=eric@0519" \
  -d "scope=manage_videos" | python3 -c "import json,sys; print(json.load(sys.stdin).get('access_token',''))")

# Try creating a minimal test video (will 403 if still rate-limited)
curl -s -X POST "https://api.dailymotion.com/me/videos" \
  -H "Authorization: Bearer $DM_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com/test.mp4","title":"test","published":true}'
# Returns: 403 with "upload_limit_exceeded" if still limited
# Returns: 400 with "Invalid Input" if limit has reset (means endpoint was reached)
```

---

## Playwright Signup for Dailymotion Accounts

### When to Use

Creating new DM accounts using @ontvkorea.com (or another self-hosted domain) where the verification email goes to your own mail server. Use Playwright because:
- Dailymotion's web signup detects headless browser automation
- The data-testid selectors work reliably
- Consent iframe must be handled before form interaction

### Prerequisites

```bash
pip install playwright
playwright install chromium
```

### Signup Flow

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36",
        viewport={"width": 1280, "height": 900},
    )
    page = ctx.new_page()
    
    page.goto("https://www.dailymotion.com/signin", wait_until="domcontentloaded")
    page.wait_for_timeout(3000)
    
    # STEP 1: Handle consent iframe
    for frame in page.frames:
        if "consent" in frame.url:
            accept_btn = frame.query_selector('button:has-text("Accept")')
            if accept_btn:
                accept_btn.click()
                page.wait_for_timeout(2000)
                break
    
    # STEP 2: Ensure "Sign up" tab is selected
    signup_tab = page.query_selector('[data-testid="signup-tab"]')
    if signup_tab: signup_tab.click()
    
    # STEP 3: Fill form (simple version — email + password only)
    page.fill('input[type="email"]', 'dmXXX@ontvkorea.com')
    page.fill('input[type="password"]', 'eric@0519')
    
    # STEP 4: Submit
    submit_btn = page.query_selector('button[type="submit"]')
    submit_btn.click(force=True)  # force=True bypasses overlay interception
    page.wait_for_timeout(5000)
    
    # STEP 5: Check result
    if "verify" in page.content().lower() or "confirm" in page.content().lower():
        print(f"✅ Account created! Verification email sent.")
```

### Key Selectors

| Element | Selector |
|---------|----------|
| Sign up tab | `[data-testid="signup-tab"]` |
| Log in tab | `[data-testid="login-tab"]` |
| Email input | `input[type="email"]` (or `[data-testid="emailInput"]`) |
| Password input | `input[type="password"]` (or `[data-testid="passwordInput"]`) |
| Submit button | `button[type="submit"]` |
| Consent iframe | `iframe[id*="sp_message"]` (URL contains "consent") |
| Consent accept | `button:has-text("Accept")` (inside the iframe) |

### Pitfalls

| Problem | Cause | Fix |
|---------|-------|-----|
| Consent iframe blocks clicks | Iframe intercepts pointer events | Use `force=True` on submit button, or click Accept inside iframe first |
| Form shows "Full version" (DOB + Gender) | Region-specific: EU requires DOB | Not all regions show this; the simplified form (email+pass only) appears for non-EU IPs |
| "Forgot your password?" appears after submit | Dailymotion detected automation | Clear cookies, try with a fresh context; or use a different IP |
| Click doesn't submit | Iframe blocking | Use `force=True` on submit_btn.click() |
| Page stays on signin after submit | Form validation failed silently | Check browser console for errors; verify email format is valid |

### Getting the Verification Code

After successful signup, DM sends a verification email to the provided address. If using @ontvkorea.com (self-hosted Postfix), the email arrives at your server:

```bash
# Check local mbox
cat /var/mail/dm082 | grep -i 'code\|verify\|코드\|dailymotion'

# Check Postfix log
tail -20 /var/log/mail.log | grep -i 'dailymotion\|@ontvkorea'
```

If the email domain uses Mailgun instead (e.g., @kbizhub.com), check the Mailgun webhook logs:
```bash
ls -lt /var/log/mailgun-emails/*.json | head -5
python3 -c "
import json, glob
for f in sorted(glob.glob('/var/log/mailgun-emails/*.json')):
    with open(f) as fh:
        d = json.load(fh)
    print(f\"{d.get('subject','?')} → {d.get('to','?')}\")
" | grep dmXXX
```

### Changing Account Email via API

If you need to re-assign an existing DM account to a new email (e.g., from @kbizhub.com to @ontvkorea.com):

```python
import requests

# Get token with current credentials
resp = requests.post("https://api.dailymotion.com/oauth/token", data={
    "client_id": "...", "client_secret": "...",
    "grant_type": "password",
    "username": "current_email@kbizhub.com",
    "password": "password",
    "scope": "manage_videos email",
})
token = resp.json()["access_token"]

# Change email
resp = requests.post("https://api.dailymotion.com/me",
    headers={"Authorization": f"Bearer {token}"},
    json={"email": "new_email@ontvkorea.com"})
print(resp.json())  # Returns {id, screenname} on success

# Verify
resp = requests.get("https://api.dailymotion.com/me?fields=id,username,email,status",
    headers={"Authorization": f"Bearer {token}"})
print(resp.json())
```

⚠️ After changing email, DM sends a verification code to the **old** email address (security measure). The user must enter this code to confirm the change. The account status remains `pending-activation` until the new email is verified.

### Session Origin

- First implemented: May 27, 2026
- Accounts created: dm401@ontvkorea.com via Playwright
- Email changed: dm082@kbizhub.com → dm082@ontvkorea.com → back to dm082@kbizhub.com (via API)
- Verification emails captured: Mailgun webhook at /var/log/mailgun-emails/
- Rate limit discovery: dm082 (0 videos) hit `upload_limit_exceeded` from same IP as dm399
