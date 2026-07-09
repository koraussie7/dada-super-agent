# Dailymotion API Setup Guide

## Prerequisites
- Dailymotion account
- API Key + Secret (from DM Studio)

## Steps

### 1. Create API Key
1. Log into **Dailymotion Studio** with Owner/Admin account
2. Go to: **Settings → Organization → API Keys**
3. Click **Create API key**
4. Select scope: `manage_videos`
5. Save the displayed `api_key` and `api_secret`

### 2. Get a User Token (Required for Upload)

**⛔ CRITICAL**: `client_credentials` (app token) **cannot upload videos**. You MUST use a **user token** (password grant).

```python
import requests
resp = requests.post("https://api.dailymotion.com/oauth/token", data={
    "client_id": DM_API_KEY,
    "client_secret": DM_API_SECRET,
    "grant_type": "password",
    "username": "your_dm_email",
    "password": "your_dm_password",
    "scope": "manage_videos",
})
data = resp.json()
user_token = data["access_token"]
user_id = data["uid"]  # e.g. "x2zpwdc"
```

The `uid` in the response is the authenticated user's channel ID.

### 3. Upload a Video

```python
# Get upload URL
resp = requests.get("https://api.dailymotion.com/file/upload",
    headers={"Authorization": f"Bearer {user_token}"})
upload_url = resp.json()["upload_url"]

# Upload file
with open("video.mp4", "rb") as f:
    resp = requests.post(upload_url, files={"file": ("video.mp4", f, "video/mp4")})
hosted_url = resp.json()["url"]

# Create + publish video
resp = requests.post("https://api.dailymotion.com/me/videos",
    headers={"Authorization": f"Bearer {user_token}"},
    data={
        "url": hosted_url,
        "title": "My Video",
        "channel": "tv",
        "published": "true",
        "private": "false",
        "is_created_for_kids": "false",
    })
video_id = resp.json()["id"]
```

### 4. Delete a Video

```python
requests.delete(f"https://api.dailymotion.com/video/{video_id}",
    headers={"Authorization": f"Bearer {user_token}"})
```

## Scopes Reference

Valid DM OAuth scopes (there is NO `upload_videos` scope):

| Scope | Purpose |
|-------|---------|
| `read` | Read public data |
| `write` | Write public data |
| `delete` | Delete content |
| `manage_videos` | **Required for uploads** |
| `manage_comments` | Manage comments |
| `manage_playlists` | Manage playlists |
| `email` | Access email |
| `userinfo` | Read user info |

## Account Creation via Catch-All Email

Use a domain with Mailgun catch-all to create unlimited DM accounts:

1. **Add domain** to Mailgun, configure MX records, enable `wildcard: true`
2. **Create Mailgun route**:
   ```
   Expression: match_recipient(".*@yourdomain.com")
   Actions: forward("https://yourserver.com/mailgun/webhook"), stop()
   ```
3. **Postfix catch-all** (if server hostname matches the domain):
   ```bash
   echo "@yourdomain.com root" >> /etc/postfix/virtual
   postmap /etc/postfix/virtual
   postconf -e "virtual_alias_maps = hash:/etc/postfix/virtual"
   postfix reload
   ```
4. **Webhook server** (simple Python HTTP on port 8088):
   - Listens for POST from Mailgun
   - Saves raw + parsed email to `/var/log/mailgun-emails/`
   - File: `/root/.hermes/hermes-agent/mailgun_webhook.py`
5. **Caddy route** to proxy `/mailgun/*` → localhost:8088
6. **Mailgun API access**: Use SMTP SASL password as API key:
   ```python
   # Auth with api:$SMTP_PASSWORD from Postfix sasl_passwd
   curl -s --user "api:pw_from_sasl_passwd" "https://api.mailgun.net/v3/routes"
   ```
7. **Register on DM**: Use `dmXXX@yourdomain.com` / `eric@0519` (or standard password). DOB: Jan 1 1990. DM has aggressive bot detection — register manually.
8. **Get verification code**:
   ```bash
   grep '"subject"' /var/log/mailgun-emails/*.json | grep verification
   # Returns: "123456 is your verification code"
   ```
9. **One API app for all accounts**: Same `client_id`/`client_secret` works for every user token. Only username/password changes.

## Troubleshooting

| Error | Cause | Fix |
|-------|-------|-----|
| `"Malformed access token"` | Token string is not a valid DM token | Use password grant, not raw API key as token |
| `"Invalid credentials"` (password grant) | Wrong email or password | Verify DM account credentials |
| `"Insufficient rights for route"` | Token is app-level (client_credentials), not user-level | Use password grant |
| `"url parameter is not reachable"` | External URL can't be accessed by DM | Must use hosted URL from Step 2 |
| `"Can't use me with no user authenticated"` | App token used for `/me` endpoint | Switch to user token |

## Reference
- Upload API docs: https://developers.dailymotion.com/docs/upload-videos
- Auth docs: https://developers.dailymotion.com/docs/authenticate
- Python SDK: `pip install dailymotion` (v0.2.5 — has get_access_token() bug)
