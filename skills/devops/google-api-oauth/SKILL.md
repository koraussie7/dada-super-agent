---
name: google-api-oauth
title: Google API OAuth 2.0 — Headless Server Setup
description: Authenticate any Google API (Blogger, YouTube, Drive, Gmail) on a headless server using the PKCE OOB flow. Covers project setup, consent screen, token exchange, and refresh.
version: 1.0.0
author: Hermes Agent
tags: [google, oauth, api, authentication, pkce]
---

# Google API OAuth 2.0 for Headless Servers

## When to use

Any time the user wants to call a Google API (Blogger, YouTube Data, Google Drive, Gmail, etc.) from a server with no display/browser.

## Do NOT use

- For read-only public data (use API keys instead)
- When a service account with domain-wide delegation is available for Google Workspace
- When the user already has a valid OAuth token file

## Prerequisites

- A Google Cloud project
- The target API enabled (API & Services → Library)
- A Desktop OAuth 2.0 Client ID (API & Services → Credentials → Create Credentials → OAuth Client ID → Desktop App)
- The user has a real browser (their MacBook) for the one-time consent flow

## Step-by-step

### 1. Client Secret JSON

The user downloads the JSON from Google Cloud Console.
Save to a project-appropriate path like `~/.youtube/client_secret.json` or `~/blog-content/blogger_client_secret.json`.

### 2. OAuth Consent Screen

The user must configure this ONCE per project:
- Go to API & Services → OAuth Consent Screen
- User Type: **External**
- Add their email as a **Test User**
- (No need to publish the app — Testing mode is sufficient)

### 3. Authorization URL Generation

Use `google_auth_oauthlib.flow.InstalledAppFlow` with `redirect_uri='urn:ietf:wg:oauth:2.0:oob'`:

```python
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ['https://www.googleapis.com/auth/blogger']  # or youtube.upload, etc.
REDIRECT_URI = 'urn:ietf:wg:oauth:2.0:oob'  # IMPORTANT: OOB for headless

flow = InstalledAppFlow.from_client_secrets_file(
    SECRET_FILE, SCOPES, redirect_uri=REDIRECT_URI)

auth_url, _ = flow.authorization_url(prompt='consent', access_type='offline')

# CRITICAL: Save the PKCE code_verifier before the URL leaves this process
code_verifier = flow.code_verifier  # <-- stored at flow level, not client level
with open('code_verifier.txt', 'w') as f:
    f.write(code_verifier)
```

⚠️ **Pitfall**: The `flow` object cannot be pickled (contains a lambda). Save only the `flow.code_verifier` string.

⚠️ **Pitfall**: Each `authorization_url()` call generates a new code_verifier. The URL and verifier are a PAIR — you cannot mix them.

### 4. User Consent (one-time)

Send the generated URL to the user. They open it on their MacBook:
- Log in
- Click "Allow"
- Copy the authorization code

### 5. Token Exchange

Use the saved code_verifier with the SAME client_secret to exchange the code:

```python
import requests, json
with open(SECRET_FILE) as f:
    cfg = json.load(f)["installed"]
with open('code_verifier.txt') as f:
    code_verifier = f.read().strip()

r = requests.post(cfg["token_uri"], data={
    "client_id": cfg["client_id"],
    "client_secret": cfg["client_secret"],
    "code": auth_code,           # from user
    "code_verifier": code_verifier,
    "redirect_uri": REDIRECT_URI,
    "grant_type": "authorization_code",
})
token_data = r.json()
```

Then create credentials:
```python
from google.oauth2.credentials import Credentials
creds = Credentials(
    token=token_data.get("access_token"),
    refresh_token=token_data.get("refresh_token"),
    token_uri=cfg["token_uri"],
    client_id=cfg["client_id"],
    client_secret=cfg["client_secret"],
    scopes=SCOPES,
)
```

Save as JSON (for `from_authorized_user_file`) or pickle, depending on the API client's expected format.

### 6. Token Refresh (automatic)

All Google API clients handle refresh automatically when using `Credentials`:

```python
from google.auth.transport.requests import Request
if creds and creds.expired and creds.refresh_token:
    creds.refresh(Request())
```

## Common Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `invalid_grant: Missing code verifier` | New flow object ≠ original | Must use saved `code_verifier` from Step 3 |
| `invalid_grant: Invalid code verifier` | URL/verifier pair mismatch | Regenerate URL + re-consent |
| `access_denied` (403 with "not completed verification") | User not added as Test User | Add their email to OAuth Consent Screen → Test Users |
| `The caller does not have permission` | Service account writing to personal Gmail blog | Use OAuth (user consent), not service account |
| `Resource has been exhausted` | API quota exceeded | Wait 24h or reduce batch size |

## Pitfalls

- **Service accounts CAN read Blogger blogs but CANNOT write** to personal Gmail-owned blogs. Always use OAuth with user consent for write operations.
- **Google blocks headless browser login** (Selenium, Playwright, Xvfb, browser tool's Chrome) — do not attempt automated login. Use API OAuth instead. Confirmed: ALL headless methods timeout on Google domains (example.com works fine as control). The blocking is Google-side, not a tool configuration issue.
- **Some Google properties are API read-only**: Blogger settings (locale/language, adult content flag) can be read via `GET /blogs/{blogId}` but have NO API endpoint for modification. Settings changes require a real browser with cookie-based login — which Google blocks from automation. Workaround: provide the user with clickable steps for their physical browser.
- **`flow.run_console()` doesn't exist** in google-auth-oauthlib ≤ 1.4.0. Use manual PKCE flow instead.
- **App passwords (SMTP)** only work for IMAP/SMTP, not for web API authentication.

## Templates

See `templates/` for:
- `oauth_exchange.py` — Complete URL generation + token exchange script
