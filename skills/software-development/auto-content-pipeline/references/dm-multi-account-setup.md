# DM Multi-Account Rotation Reference

## Problem

Dailymotion enforces a 35-video-per-day rate limit per account on `POST /me/videos`. When uploading many files, a single account hits this limit quickly.

## Solution

Maintain multiple DM accounts and rotate between them. When one hits the limit, switch to the next automatically.

## Key Implementation Details

### 1. Account Data Structure

```python
# Per-account state
{
    "username": "dm399@kbizhub.com",
    "password": "eric@0519",
    "channel_id": "x54xeas",
    "token": None,            # Cached OAuth token
    "used_today": 0,          # Uploads today
    "daily_limit": 35,        # Per-account limit
    "active": True,           # False if pending-activation
}
```

### 2. Token Caching

Each account caches its own OAuth token so re-login isn't needed on every switch:

```python
async def _get_user_token(self, scope="manage_videos"):
    acc = self._current_account
    if acc["token"]:
        return acc["token"]
    # ... fetch new token via password grant ...
    acc["token"] = data.get("access_token", "")
    return acc["token"]
```

### 3. Account Switching

```python
async def switch_account(self):
    """Switch to next available account. Returns True if switched."""
    for i in range(len(self.accounts)):
        idx = (self._current_account_idx + 1 + i) % len(self.accounts)
        acc = self.accounts[idx]
        if acc["active"] and acc["used_today"] < acc["daily_limit"]:
            self._current_account_idx = idx
            self.username = acc["username"]
            self.password = acc["password"]
            self.channel_id = acc["channel_id"] or ""
            self._user_access_token = acc["token"]
            return True
    return False
```

### 4. Upload with Auto-Rotation

```python
async def upload_video(self, file_path, title, ...):
    for attempt in range(len(self.accounts)):
        acc = self._current_account
        try:
            upload_info = await self.get_upload_url()
            hosted_info = await self.upload_file(file_path, upload_info["upload_url"])
            result = await self.create_video(hosted_info["url"], title, ...)
            acc["used_today"] += 1
            return result
        except httpx.HTTPStatusError as e:
            error_text = (await e.response.aread()).decode()
            if "upload_limit" in error_text:
                acc["used_today"] = 35  # Mark exhausted
                if await self.switch_account(): continue
                raise RuntimeError("All accounts rate limited")
            elif "activation" in error_text.lower():
                acc["active"] = False
                if await self.switch_account(): continue
                raise RuntimeError("All accounts inactive/pending")
            raise
    raise RuntimeError(f"Upload failed after {len(self.accounts)} attempts")
```

### 5. Rate Limit Error Pattern

The 403 error from DM when rate limited:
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

### 6. Account Status Check

Check if an account is still active via the `/me` endpoint:
```bash
curl -s -H "Authorization: Bearer $TOKEN" \
  "https://api.dailymotion.com/me?fields=id,username,status"
# → {"id": "x54x790", "username": "yeonje-ug.101", "status": "pending-activation"}
#   "active" = ready, "pending-activation" = needs email verification
```

### 7. Verification Code via Mailgun Webhook

DM sends verification codes from `noreply@dailymotion.com` or `no-reply@notifications.dailymotion.com`. When the account's email domain uses Mailgun inbound routing, these arrive at the webhook receiver:

- Webhook: `~/.hermes/hermes-agent/mailgun_webhook.py` (port 8088)
- Storage: `/var/log/mailgun-emails/` (JSON + raw files)
- Subject format: `"653385 - 귀하의 확인 코드"` or `"205232 is your verification code"`
- Check: `for f in /var/log/mailgun-emails/*.json; do python3 -c "import json; d=json.load(open('$f')); print(d.get('subject',''))" 2>/dev/null; done`

## Config Pattern

```python
# app/config.py
DM_ACCOUNTS = [
    {"username": "dm399@kbizhub.com", "password": "eric@0519", "channel_id": "x54xeas"},
    {"username": "dm082@kbizhub.com", "password": "eric@0519", "channel_id": "x54x790"},
]
```

## Session Origins

- First implemented: May 27, 2026 session
- Accounts: dm399 (active, 35/day limit), dm082 (pending-activation)
- Running on 225 server (185.55.243.225)
