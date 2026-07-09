# Dailymotion Upload Flow

## Token Types

DM has two distinct token types that behave very differently:

| Aspect | App Token (client_credentials) | User Token (password/authorization_code) |
|--------|-------------------------------|------------------------------------------|
| `uid` field | `null` | Channel ID (e.g. `x2zperu`) |
| `/me` endpoint | 400 "Can't use `me' with no user authenticated" | Returns user info |
| `POST /me/videos` | 403 Forbidden | ✅ Works |
| `POST /user/<id>/videos` | 403 Forbidden | ✅ Works |
| `GET /file/upload` | ✅ Returns upload URL | ✅ Returns upload URL |
| Best for | Search, browse, read metadata | Uploading, publishing, managing videos |

### Getting a User Token

```python
import requests

resp = requests.post("https://api.dailymotion.com/oauth/token", data={
    "client_id": "YOUR_API_KEY",
    "client_secret": "YOUR_API_SECRET",
    "grant_type": "password",
    "username": "dm_account_email",
    "password": "dm_account_password",
    "scope": "manage_videos",
})

if resp.status_code == 200:
    token = resp.json()["access_token"]
    print(f"Scope: {resp.json().get('scope')}")
    print(f"UID: {resp.json().get('uid')}")  # Should have a value like x2zperu
else:
    # "invalid_grant" = wrong email or password
    print(f"Auth failed: {resp.json()}")
```

## Full Upload Flow

### Flow A: File Upload (upload local video)

1. **Get upload URL** — `GET /file/upload` with Bearer token
2. **Upload file** — POST to upload_url with `multipart/form-data`, field name `file`
3. **Create video** — `POST /me/videos` with `url` (the hosted URL from step 2)
4. **Publish with metadata** — `POST /video/{id}` with `published=true`, `title`, `channel`, `tags`, etc.

```python
# Step 1
resp = requests.get("https://api.dailymotion.com/file/upload",
    headers={"Authorization": f"Bearer {user_token}"})
upload_url = resp.json()["upload_url"]

# Step 2 (large file, long timeout)
with open("video.mp4", "rb") as f:
    resp = requests.post(upload_url, files={"file": f}, timeout=7200)
hosted_url = resp.json()["url"]

# Step 3: Create draft video
resp = requests.post("https://api.dailymotion.com/me/videos",
    headers={"Authorization": f"Bearer {user_token}"},
    data={"url": hosted_url})
video_id = resp.json()["id"]

# Step 4: Publish with metadata
requests.post(f"https://api.dailymotion.com/video/{video_id}",
    headers={"Authorization": f"Bearer {user_token}"},
    data={
        "published": "true",
        "title": "My Video Title",
        "channel": "tv",
        "is_created_for_kids": "false",
        "tags": "tag1,tag2,tag3",
    })
```

### Flow B: External URL (no file upload, same rate limits)

Same as Flow A but skip steps 1-2. Use your own server's video URL directly in step 3.

**⚠️ Rate limits still apply per account (~35/day) and per IP.** External URL registration only avoids DM's file upload size/duration limits, NOT the daily upload quota.

**Video replacement (PATCH) has NO rate limit.** If a video fails with `encoding_error`, use PATCH to replace it instead of deleting and re-creating.

### C# Reference (colakkonur/DailymotionVideoUploadConsole)

Working C# implementation uses hardcoded user token:
- `POST /me/videos` with `url` → returns video `id`
- `POST /video/{id}` with `published=true`, `title`, `channel`, `is_created_for_kids=false`, `tags`

This confirms the two-step publish approach works.

## Multi-Account Rotation Strategy

Dailymotion's per-account upload limit is ~35 videos/day. To scale beyond this, use multiple DM accounts rotating across different IPs (or the same IP with session rotation).

### Account Creation via Domain Catch-All

If you control a domain (e.g. `kbizhub.com`) with Postfix accepting mail locally:

1. **Set up Postfix catch-all** for the domain (see `server-ops` skill)
2. **Create DM accounts** using the pattern `dm{NNN}@yourdomain.com`
3. **Receive verification email** via `/var/mail/root`
4. **Create API app** in DM developer dashboard for each account (or reuse same API keys)

**Account naming convention used:** `dm082@kbizhub.com`, `dm399@kbizhub.com`, etc.

### API Key Reuse Strategy

Multiple DM accounts can share the same API client_id/client_secret. The authentication is per-account:
- Same `client_id`/`client_secret` + different `username`/`password`
- Each account gets its own user token via password grant
- Tokens are cached until expiry (10h), then regenerated

### Account Rotation in Code

```python
DM_ACCOUNTS = [
    {"email": "dm082@kbizhub.com", "password": "...", "channel": "x???"},
    {"email": "dm399@kbizhub.com", "password": "...", "channel": "x54xeas"},
    {"email": "buldak747@gmail.com", "password": "...", "channel": "x2zpwdc"},
]

# Rotate: file N → account N % len(accounts)
current_account = DM_ACCOUNTS[file_index % len(DM_ACCOUNTS)]
token = get_user_token(current_account)
result = upload_video(file_path, token)
```

### IP Rotation Options

| Method | Description | Setup |
|--------|-------------|-------|
| Multi-server SSH | Copy files to 110/VPS3, upload from each | `scp` + `ssh` + remote `python3` |
| Outline VPN | 5-country nodes, 10 keys each = 50 IPs | Install Outline server on VPS |
| IPv6 rotation | 64 IPs from /48 subnet | `curl --interface` or per-request source IP |
| Proxy rotation | HTTP/SOCKS proxy list | httpx with `proxies=` param |

### Pitfalls

- ⚠️ **Verification email bounces** if Postfix doesn't have catch-all or matching local user. Set up virtual alias maps first.
- ⚠️ **Same API keys** work across accounts — only the `username`/`password` changes.
- ⚠️ **Rate limit resets** are per-account, typically daily. Track per-account counts.
- ⚠️ **DM account creation requires email verification** — automated email reading from `/var/mail/root` is possible but Dailymotion's verification link expires.

## SDK Bug Fix (v0.2.5)

The `dailymotion` Python SDK v0.2.5 crashes when using `client_credentials` grant type. The `get_access_token()` method unconditionally accesses `self._grant_info['username']` which doesn't exist for this grant type.

**Error:** `KeyError: 'username'` at line 305 of `dailymotion.py`.

**Fix:** In the `else` branch of `get_access_token()` (~line 301-310), replace the unconditional `'username': self._grant_info['username']` with a conditional:

```python
# Fixed:
params = {
    'grant_type': self._grant_type,
    'client_id': self._grant_info['key'],
    'client_secret': self._grant_info['secret'],
    'scope': ' '.join(...),
}
if self._grant_type == 'password':
    params['username'] = self._grant_info['username']
    params['password'] = self._grant_info['password']
elif 'username' in self._grant_info:
    params['username'] = self._grant_info['username']
```

Apply the fix directly to `/root/ott-project/venv/lib/python3.11/site-packages/dailymotion.py`.

## Channel ID Discovery

Find a DM channel ID via the API:

```python
import requests

# Method 1: Search by partial username
resp = requests.get("https://api.dailymotion.com/users",
    params={"search": "buldak747", "fields": "id,username,screenname"},
    headers=headers)
# → [{"id": "x2zpwdc", "username": "buldak747", ...}]

# Method 2: Direct username lookup
resp = requests.get("https://api.dailymotion.com/user/buldak747",
    params={"fields": "id,username,screenname,videos_total,views_total"},
    headers=headers)
# → {"id": "x2zpwdc", "username": "buldak747", "videos_total": 24, ...}

# Method 3: Extract from DM profile URL
# https://www.dailymotion.com/buldak747 → username = "buldak747"
# https://www.dailymotion.com/partner/x2zpwdc/analytics/overview → channel ID = "x2zpwdc"
```

## Python Uploader Reference

**Jan-Barrera/Simple-DailyMotion-Uploader** — a clean Python implementation using password grant:

```python
from dailymotion import Dailymotion

d = Dailymotion()
d.set_grant_type('password',
    api_key=API_KEY, api_secret=API_SECRET, scope=['manage_videos'],
    info={'username': 'email', 'password': 'pass'})

file_url = d.upload('/path/to/video.mp4')  # Returns hosted file URL (string)
result = d.post('/me/videos', {
    'url': file_url, 'title': 'Title', 'channel': 'tv',
    'published': 'true', 'tags': 'tag1,tag2',
})
video_id = result['id']  # Video ID from create response
```

Key differences from C# approach: uses password grant (not hardcoded Bearer), creates+publishes in single call.

## Channel Info

Known DM channels for this project:

| Username | Screenname | Channel ID | Videos | Views | Notes |
|----------|-----------|-----------|--------|-------|-------|
| `buldak747` | buldak747 | `x2zpwdc` | 24 | 26,853 | Main account, login email: `buldak747@gmail.com` |
| `koraussie` | ontv1 | `x2zperu` | 3 | 93 | Linked to buldak747 |

### API Keys Used

| Key | Secret | Status |
|-----|--------|--------|
| `218c6f92adb957144f34` | `e1f6924c62a84c25b3a9eae8f7b5da781595b71a` | Old (config.py) |
| `269e35bf1725b789ceaf` | `748e9115d72b2cd482bf4ed600bd31601b1e43a7` | Active (May 2026) |
| `b130f5908701ed71bf96` | `a2dc857a67aa8e6c11cf1df2f013e55ade29bbf3` | Latest (May 2026) |

## SDK vs Raw HTTP

The `dailymotion` Python SDK v0.2.5:
- `upload(file_path)` → returns `url` of hosted file (NOT video ID)
- Does NOT call `/me/videos` — caller must do that separately
- `set_grant_type('client_credentials', ...)` → app token only
- No built-in support for password grant via SDK (must use raw HTTP or subclass)

## Common Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `401 Malformed access token` | Token string is invalid | Generate new token via OAuth |
| `403 Insufficient rights... Required scopes: manage_videos` | App token used on `/me/videos` | Use user token (password grant) |
| `400 Can't use 'me' with no user authenticated` | App token on `/me` endpoint | Use user token |
| `400 invalid_grant` | Wrong email or password in password grant | Verify DM account credentials |
| `501 Invalid method name` | Wrong endpoint path | Check DM API docs for correct path |
| `encoding_error` | DM couldn't fetch/transcode the video | Check URL accessibility, format; use PATCH to replace (no rate limit) |
