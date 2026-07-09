# YouTube Shorts Uploader

**Script**: `/root/scripts/youtube_shorts_uploader.py`

Lightweight short-video uploader for YouTube, designed for batch/cron operation with no thumbnail generation (Shorts don't use custom thumbnails). Uploads to channel @kpopinmyanmar (K drama shorts, 51 subscribers).

## Features

- OAuth 2.0 with token persistence (one-time browser setup, then fully headless)
- Batch upload all unuploaded shorts from `/var/www/shorts/`
- Cron mode: detects new files, uploads, tracks history in `~/.youtube/uploaded_log.json`
- Auto-generates YouTube-optimized Korean titles with emoji + #Shorts tag
- Rate-limit aware: 30s delay between uploads
- Upload state tracked at `/root/ott-project/data/youtube_upload_state.json`

## OAuth Setup (One-Time)

YouTube uploads require OAuth 2.0 — API keys alone CANNOT upload. For a headless server, use the **OOB (out-of-band)** flow.

### ⚠️ CRITICAL: OAuth Client Type Matters

| Client Type | Token Exchange | Works Headless? |
|-------------|---------------|-----------------|
| **Desktop app** | PKCE (no client_secret needed) | ✅ Yes (OOB flow) |
| **Web application** | Requires client_secret | ❌ Can't see secret after creation |

**Always select "Desktop app"** when creating the OAuth client. "Web application" type requires a client_secret that is hidden after creation.

### Step-by-Step

```bash
# 1. Server: Start the OAuth setup script
python3 /root/scripts/youtube_oauth_setup.py
```

The script prints an authorization URL. Send this URL to the user.

Then:
1. User opens the URL on their local machine browser
2. Logs in with the YouTube channel owner's Google account
3. Clicks "Continue" to authorize `youtube.upload` scope
4. COPIES the authorization code (a long string like `4/1AdV...`)
5. Sends the code back

```bash
# 3. Server: When user sends the code back, the agent
#    exchanges it for tokens via:
#    POST https://oauth2.googleapis.com/token
#      code=xxx&client_id=xxx&redirect_uri=urn:ietf:wg:oauth:2.0:oob&grant_type=authorization_code
#
#    Token saved to ~/.youtube/token.json
```

Token auto-refreshes. No re-auth needed unless revoked.

### Common Error: 403 access_denied

**Korean error message:**
```
액세스 차단됨: K Drama Shorts Uploader은(는) Google 인증 절차를 완료하지 않았습니다.
```

**FIX:** Add channel owner's email as a Test User:
```
Google Cloud Console → API & Services → OAuth consent screen
→ "Test users" section → + ADD USERS
→ Enter channel owner's email → SAVE
```

### What Does NOT Work for YouTube Upload

| Method | Why it fails |
|--------|-------------|
| **API Key** (`AIzaSy...`) | Read-only. YouTube API requires OAuth. |
| **ADC credentials** (`gcloud auth application-default-login`) | Scopes are `cloud-platform`, not `youtube.upload`. Cannot retrofit. |
| **Service Account** | No YouTube channel. Requires domain-wide delegation + G Workspace. |
| **Gemini API key** | Different Google API entirely. |

## Usage

```bash
python3 /root/scripts/youtube_shorts_uploader.py --status
python3 /root/scripts/youtube_shorts_uploader.py --batch --max 5
python3 /root/scripts/youtube_shorts_uploader.py /path/to/short.mp4 --title "드라마 명장면 🔥"
python3 /root/scripts/youtube_shorts_uploader.py --cron
```

## Title Generation

Randomized Korean dramatic phrases seeded by file hash:
```python
titles = [
    f"{drama} 반전 장면 🔥 #Shorts",
    f"{drama} 명장면 모음 ⚡ #Shorts",
    f"{drama} 대박 장면 💥 #Shorts",
]
```

## Upload Metadata

| Field | Value |
|-------|-------|
| Privacy | `public` (configurable) |
| Category | 22 (Entertainment) |
| Tags | kpop, myanmar, drama shorts, k-drama, shorts |
| Description | `#드라마 #shorts #kpopinmyanmar` |

## Channel Info

| Setting | Value |
|---------|-------|
| Channel | K drama shorts / @kpopinmyanmar |
| Channel ID | UCbzBuynwqXOjf1qJ5QteCvA |
| Subscribers | 51 |
| Upload directory | `/var/www/shorts/` |
| Token file | `~/.youtube/token.json` |
| Upload log | `~/.youtube/uploaded_log.json` |
