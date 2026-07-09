# YouTube Upload Setup & Quota

## OAuth 2.0 Setup (Headless Server)

### 1. Google Cloud OAuth Client

1. https://console.cloud.google.com/ → Project with YouTube Data API v3 enabled
2. **API & Services → Credentials → Create OAuth 2.0 Client ID → "Desktop app"**
3. Download JSON → save to `~/.youtube/client_secret.json`

### 2. CRITICAL: Test Users (403 access_denied)

**This is the #1 cause of failed auth.** After creating the OAuth client, you MUST:

1. Go to **API & Services → OAuth consent screen** (same project)
2. Scroll to **"Test users"** section
3. **+ ADD USERS** → enter the channel owner's email (e.g. `interpiawaterloo@gmail.com`)
4. **Save**

**Without this, the 403 error looks like:**
```
액세스 차단됨: K Drama Shorts Uploader은(는) Google 인증 절차를 완료하지 않았습니다
403 오류: access_denied
```

The exact OAuth error details:
```
access_type=offline scope=https://www.googleapis.com/auth/youtube.upload
response_type=code redirect_uri=urn:ietf:wg:oauth:2.0:oob
state=... client_id=...apps.googleusercontent.com
```

**Fix**: Add the email as test user OR publish the app to "In production" (requires Google verification, takes days).

### 3. Headless Auth Flow (OOB)

For servers without a browser, use the **out-of-band (OOB)** flow:

```python
from google_auth_oauthlib.flow import InstalledAppFlow
SCOPES = ['https://www.googleapis.com/auth/youtube.upload']
flow = InstalledAppFlow.from_client_secrets_file('client_secret.json', SCOPES)
flow.redirect_uri = 'urn:ietf:wg:oauth:2.0:oob'  # ← CRITICAL for headless
auth_url, _ = flow.authorization_url(
    access_type='offline', include_granted_scopes='true', prompt='consent')
print(auth_url)
```

**Flow**:
1. Server prints URL → send to user via chat (Telegram)
2. User opens URL on their local machine's browser with Test User account
3. User clicks "Continue" → sees a long authorization code
4. User copies the code → sends back via chat
5. Server exchanges code: `flow.fetch_token(code=code)` → saves `token.json`

The token includes a **refresh token** (because `access_type='offline'` + `prompt='consent'`). Auto-refreshes on expiry.

### 4. What Does NOT Work for YouTube Upload

| Method | Error | Why |
|--------|-------|-----|
| **API key alone** (`AIzaSy...`) | Auth error | Read-only, can't upload |
| **ADC** (`gcloud auth application-default-login`) | `invalid_scope` | Scope is cloud-platform, not youtube.upload |
| **Service account** (`xxx@project.iam.gserviceaccount.com`) | Needs JSON key | Needs key file + domain-wide delegation |
| **run_local_server() headless** | Unreachable callback | Callback goes to localhost — nobody can reach the server |

### 5. OAuth Client Secret Visibility

Since late 2025, Google **hides client secrets** in the Cloud Console UI after creation. You can create new secrets but must note them at creation time. If lost, create a new client entirely.

## Quota

YouTube Data API v3 free quota: **10,000 units/day**. One upload ≈ 1,600 units → **~6 uploads/day** on free tier.

## Channel Attribution

The uploader uses OAuth authentication of the channel owner.
- Videos appear on the authenticated user's channel
- Cannot upload to a channel you don't own

## Upload Script

`/root/scripts/youtube_shorts_uploader.py` — handles single, batch, and cron uploads. State tracked in `~/.youtube/uploaded_log.json`. 30s delay between uploads.

## Token Refresh

OAuth tokens auto-refresh via stored `refresh_token`. If refresh fails, re-run `--auth` with a fresh OOB code.

## Gemini API Keys (for AI Analysis)

All keys tried this session hit quota limits. Use audio-based drama detection instead (no API key needed, see `video-content-repurposing` skill).
