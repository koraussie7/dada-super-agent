---
name: youtube-publishing
description: "Upload videos to YouTube via Data API v3 and/or Dailymotion: OAuth setup, thumbnail generation, SEO content generation, batch uploads, directory watcher automation, cron scheduling, dual-platform publishing. Also covers generating short-form videos from structured DB data using PIL + TTS + ffmpeg."
platforms: [linux, macos]
prerequisites:
  packages: [google-api-python-client, google-auth-oauthlib, Pillow, dailymotion]
  api: [YouTube Data API v3 enabled Google Cloud project, Dailymotion API key + secret]
---

# Multi-Platform Video Publishing (YouTube + Dailymotion)

Automate video uploading end-to-end: thumbnails, SEO metadata, batch processing, cron-driven directory watchers, and dual-publishing to both YouTube and Dailymotion simultaneously.

## When to Use

- User asks to upload videos to YouTube automatically
- User wants programmatic thumbnail generation for YouTube
- User needs SEO-optimized titles/descriptions/tags for uploaded videos
- User wants a watch-folder that auto-uploads new video files
- User needs to schedule recurring uploads (daily/weekly)

## Setup

### 1. Google Cloud & OAuth

YouTube Data API v3 requires OAuth 2.0. The user must do this (browser flow):

```
1. https://console.cloud.google.com/ → New Project
2. Enable YouTube Data API v3
3. Credentials → Create OAuth client ID → "Desktop app"
4. Download JSON → save as <project>/client_secret.json
```

### ⚠️ Critical: OAuth Consent Screen — Test Users

**This is the #1 cause of "403 access_denied" errors.** After creating the OAuth client ID, you MUST:

1. Go to **API & Services → OAuth consent screen** in Google Cloud Console
2. Scroll to **"Test users"** section
3. Click **+ ADD USERS** and enter the channel owner's email
4. **Save**

Without this, any non-developer account gets `403: access_denied — 앱이 인증 절차를 완료하지 않았습니다` (Korean: "app hasn't completed authentication procedure").

Alternatively, publish the app to **"In production"** status (but this requires Google's app verification which can take days).

### 2. Install Dependencies

```bash
python3 -m pip install google-api-python-client google-auth-oauthlib Pillow
```

### 3. Authenticate (Headless Server)

For a headless server (no browser), `run_local_server()` won't work. Use the **OOB (out-of-band)** flow:

```python
from google_auth_oauthlib.flow import InstalledAppFlow
SCOPES = ['https://www.googleapis.com/auth/youtube.upload']
flow = InstalledAppFlow.from_client_secrets_file('client_secret.json', SCOPES)
flow.redirect_uri = 'urn:ietf:wg:oauth:2.0:oob'  # ← CRITICAL
auth_url, _ = flow.authorization_url(access_type='offline', prompt='consent')
print(auth_url)  # Send this URL to the user
code = input("Paste the authorization code: ")
flow.fetch_token(code=code)
# Token auto-refreshes via stored refresh_token
```

**Flow**: Server sends URL via chat → User opens on local browser → Authorizes → Copies code → Sends back → Server exchanges for token.

### ⚠️ What Does NOT Work for YouTube Upload

| Method | Why it fails |
|--------|-------------|
| **API Key alone** (`AIzaSy...`) | Read-only. YouTube API requires OAuth for uploads. |
| **ADC credentials** (`gcloud auth application-default-login`) | Scopes are `cloud-platform`, not `youtube.upload`. Can't be retrofitted. |
| **Service account** (`xxx@project.iam.gserviceaccount.com`) | No real YouTube channel. Needs domain-wide delegation + Google Workspace. |
| **`run_local_server()` headless** | Callback URL is `localhost:8080` — unreachable from browser on another machine. |

### Token Persistence

Token survives across sessions via JSON file. The library auto-refreshes when expired using the stored refresh token. Only need one-time setup — no re-auth needed unless the refresh token is revoked.

## Core Components

### YouTube Uploader Script

A single Python script that handles the full pipeline:

| Feature | Method |
|---------|--------|
| OAuth token management | `get_authenticated_service()` — loads/refreshes/re-auths |
| Thumbnail generation | PIL-based 1280×720 template with gradient, badge, title, info bar |
| SEO content | Auto-generates title, description, tags from DB fields |
| Video upload | Resumable upload via `googleapiclient.http.MediaFileUpload` |
| Thumbnail set | `youtube.thumbnails().set()` after upload |
| Batch mode | Iterates over all video files in a directory |

### Thumbnail Template

1280×720 dark-theme thumbnail with:

| Element | Position | Description |
|---------|----------|-------------|
| Gradient background | Full | Dark blue gradient (#0f1322 → #1a2335) |
| Accent bar | Bottom 12px | Color-coded by category (orange=food, green=tourist, purple=spa) |
| Category badge | Top-left | Rounded rect with category name |
| Title | Center-left | Large bold text, auto-wraps at 1200px width |
| Vietnamese name | Below title | Smaller gray text |
| Rating/Price/District | Bottom bar | White text on orange footer |
| Branding | Bottom-right | "Da Nang Guide" |

Color scheme by category:
```
restaurant  → #ff8c42 (orange)
cafe        → #ffd166 (yellow)
tourist_spot → #00c875 (green)
massage_spa  → #c882ff (purple)
convenience  → #64b4ff (blue)
```

### Content Generation

SEO metadata generation from structured data:

**Title** — 30-60 chars, includes emoji + name + category
**Description** — Includes address, phone, hours, price, rating, tips, link to web app, hashtags
**Tags** — Up to 30 tags, auto-extracted from DB fields
**Category** — Uses YouTube category ID "22" (Travel & Events)

### Directory Watcher

Script that monitors a folder for new video files (.mp4, .mov, .avi, .mkw, .webm):

1. Scans directory for video files sorted by modification time
2. For each file, calls uploader with appropriate metadata
3. On success: moves to `_uploaded/` subfolder
4. On failure: moves to `_failed/` subfolder
5. Maintains `upload_log.json` with history

### Cron Integration

Recommended schedule: every 6h or daily depending on content velocity.

**Drama Shorts Pipeline Cron** (job_id: `5bb7f38f00f0`): Runs every 240min, calls `drama_shorts_generator.py --pipeline` → `youtube_shorts_uploader.py --batch`. Uploads to @kpopinmyanmar. Aligned 1h after USADISK download pipeline completes.

**⚠️ Batch cap**: The `youtube_shorts_uploader.py --batch` mode defaults to `max_uploads=5` per invocation. When more than 5 shorts are pending (common after generating across multiple cycles), a single `--batch` call leaves the rest unuploaded. Run `--batch` a second time to pick up leftovers, or use `--cron` mode instead for one-at-a-time processing.

**IMPORTANT: Always check credential readiness in cron runs.** In headless/cron mode there's no user to ask whether credentials work. The agent MUST proactively check:

1. **YouTube**: Verify `token.json` (or `youtube_token.pickle` in the old format) exists and is not corrupt. If only `client_secret.json` exists, the token was never generated (needs one-time interactive auth). If neither exists, the entire GCP setup is pending.
2. **Dailymotion**: Check `dailymotion.ini` exists AND has non-empty `api_key`/`api_secret`. The file may exist as a placeholder with empty values.
3. **Report both**: Always include platform readiness status alongside video upload results in your final output. See `references/credential-readiness.md` for the full diagnostic code and reporting templates.
4. **Minimize noise**: If everything is unconfigured and there are no videos, keep it short — one line per platform + video count. Don't repeat the full setup guide every cycle.

## Pitfalls

### OAuth & Authentication

1. **OAuth in headless server** — `run_local_server(port=0, open_browser=False)` won't work headless. Use **OOB flow** instead: set `flow.redirect_uri = 'urn:ietf:wg:oauth:2.0:oob'`, print the URL, user visits on their machine, pastes the authorization code back. See `references/shorts-uploader.md`.

2. **403 access_denied on OAuth** — The channel owner's email MUST be added as a **Test User** in **OAuth consent screen** before the auth flow works. Korean error: `액세스 차단됨: 앱이 인증 절차를 완료하지 않았습니다`. English: `Access blocked: app hasn't completed verification`. Fix: OAuth consent screen → Test users → +ADD USERS → channel owner's email → Save.

3. **ADC credentials don't work for YouTube** — `gcloud auth application-default-login` creates credentials with `cloud-platform` scope, NOT `youtube.upload`. These CANNOT be used to upload videos.

4. **OAuth client type matters** — Desktop app uses PKCE (no client_secret needed for OOB). Web application requires client_secret which Google hides after creation. Always select **Desktop app** for headless workflows.

5. **Service accounts can't upload to YouTube channels** — Returns `youtubeSignupRequired`. Only works with domain-wide delegation in Google Workspace, not for consumer Gmail accounts.

6. **API Key alone can't upload** — Keys like `AIzaSy...` are read-only. YouTube uploads always require OAuth 2.0.

### Dailymotion

7. **Dailymotion `config` variable scope** — In `upload_dailymotion()`, read `dailymotion.ini` inside the function body, not from a shared global. The `configparser.ConfigParser` object is local to each function call.

8. **Dailymotion user token scope** — Use `manage_videos` scope for both upload and publish. There is NO `upload_videos` scope.

9. **Batch upload target ambiguity** — When using `--dir` mode with `--to both`, the current batch iterates all videos to YouTube first, then Dailymotion. For true parallel, use the watcher script with `--target both`.

### Video Processing

10. **Emoji in PIL thumbnails** — PIL's FreeType doesn't render emoji. Strip emoji from text; use ASCII alternatives (`★` not `⭐`).

11. **Video-to-place matching** — Filename keyword matching is heuristic. Encode place ID in filename for reliability (e.g. `place_01_miquang.mp4`).

12. **Resumable upload timeout** — Large videos need generous timeout (600s+ in subprocess calls). The Google client uses `chunksize=-1` for resumable uploads.

13. **`const` vs `let` in embedded JS data** — If embedding JSON data in an HTML page via a second `<script>` tag that reassigns a variable, use `let`, not `const`.

### Monitoring & Cron

14. **`invalid_grant: Bad Request` OAuth refresh failure** — When the stored refresh token has expired or been revoked, the `creds.refresh(Request())` call returns `invalid_grant: Bad Request`. This signals one of: (a) the Google Cloud project is in **Testing** status and no one has authenticated within 7 days; (b) the refresh token was manually revoked; (c) the OAuth client was deleted/recreated. **Resolution**: run `--auth` from a browser-capable environment. **Prevention**: publish the Google Cloud app to **Production** status (required OAuth verification, but refresh tokens never expire). This error does NOT clear the token file — you must delete `token.json` and re-auth to recover.

15. **`run_local_server()` fallback hangs forever in headless/cron mode** — When `get_authenticated_service()` fails to refresh the token (e.g. pitfall #14), it falls through to `InstalledAppFlow.from_client_secrets_file(...).run_local_server(port=8080, open_browser=False)`. In a headless server this starts an HTTP server on port 8080 and blocks indefinitely waiting for a redirect callback that will never arrive. **Symptom in cron**: the upload command runs without errors, produces no output, and hangs until the command-level timeout kills it (often 600s). The cron log shows only the timeout exit code (124), masking the real auth failure. **Detection**: always check `token.json` expiry before calling the uploader in cron mode — if the token is more than 7 days old in a "Testing" project, it WILL fail. The existing `--auth` flag also hangs for the same reason.

**⚠️ `--status` is NOT an auth test**: The `--status` flag only reads local JSON files (`uploaded_log.json` + lists short files). It does NOT call `get_authenticated_service()` at all — so a passing `--status` with valid-looking output does NOT mean the token is good. This is a common false-negative trap in cron debugging. The only real auth test is trying `videos().insert()` or checking the refresh flow directly.

**Resolution**: delete `token.json`, then re-authenticate via OOB flow. The preferred re-auth script is `youtube_oauth.py` (not `youtube_oauth_setup.py` — which is older):

```bash
# Step 1: Generate auth URL (prints a Google OAuth URL)
python3 /root/scripts/youtube_oauth.py
# → Opens a URL the user must visit on their Mac/desktop browser
# → User authorizes → gets a code

# Step 2: Exchange code for token
python3 /root/scripts/youtube_oauth.py exchange <CODE>
# → Saves refreshed token.json with new refresh_token
```

The `youtube_oauth.py` script uses `redirect_uri='urn:ietf:wg:oauth:2.0:oob'` (OOB out-of-band flow) which prints the auth URL as text and accepts the returned code as CLI argument — no local HTTP server needed. It also saves the `code_verifier` to a temp file between steps so the PKCE exchange works. See `references/token-reauth-workflow.md` for the full recovery playbook.

**Prevention**: (a) publish the Google Cloud app to "In production" status so refresh tokens never expire; (b) add a token-freshness pre-check in the cron wrapper script that exits with a clear error message before calling the uploader, rather than letting the uploader hang; (c) use `--max 1` for the first test upload after re-auth to validate the token is working before committing to a batch.

16. **Privacy states** — Start with `private` or `unlisted` during testing. `public` publishes immediately.

### YouTube Quotas & Limits

17. **Daily upload limit (new channels)** — Brand new YouTube channels have a strict daily upload cap (~2-3 videos/day).
    ```
    HttpError 400: "The user has exceeded the number of videos they may upload."
    reason: 'uploadLimitExceeded'
    ```
    **Symptoms**: first 2 uploads succeed, 3rd+ on the same day fail with this error — even though quota is not exhausted. This is a **per-channel upload rate limit**, independent of the API quota (10,000 units/day). **Mitigations**: (a) limit batch uploads to 2 per day per new channel; (b) the limit gradually increases as the channel ages and gains subscribers; (c) if you must upload more, use multiple channels or wait 24h for reset; (d) there is no API or UI to check remaining daily upload allowance — the error is the only signal.

18. **API quota exhaustion** — The YouTube Data API has a default quota of 10,000 units/day. `videos.insert` costs ~1,600 units per upload. With 2-3 uploads/day this is fine, but avoid excessive API reads (playlist searches, channel lookups) in the same cycle.

## Video Generation from DB (Auto Video Pipeline)

Generate YouTube Shorts / TikTok-format videos directly from structured data (e.g., a `local-info-database`). This extends the skill from "upload pre-made videos" to "generate AND upload."

### Pipeline Overview

```
DB (SQLite) → PIL frames with text overlays → TTS narration → ffmpeg composition → MP4 → Upload
```

### Frame Generation (PIL)

Create 1080×1920 (vertical short) frames with Korean text overlays:

```python
from PIL import Image, ImageDraw, ImageFont

def create_video_frames(place):
    frames = [
        # Frame 1: Title card with emoji + category
        {'bg': (15, 19, 34), 'texts': [('🍜 다낭 맛집 추천', 42, 300, '#ff8c42'), ...]},
        # Frame 2: Info + optional background image
        {'texts': [('📌 ' + place['address'], 32, 480, '#a0a8c0'), ...]},
        # Frame 3: Tips card
        {'bg': (15, 19, 34), 'texts': [('💡 ' + place['tips'], 38, 420, '#ffffff'), ...]},
    ]
```

Key patterns:
- **Frame timing**: 3-5 seconds per frame, 3-4 frames per video → 9-22s total
- **Gradient overlay**: Semi-transparent bottom gradient for text readability on photos
- **Font fallback**: Always include shadow text (`draw.text((x+2, y+2), ...)`) for legibility
- **Centered layout**: `(w - tw) // 2` centering; avoid left-aligned on vertical shorts

### TTS Narration

Piped from the DB fields into a natural Korean script:

```python
narration = (
    f"다낭 {cat_name} {name}입니다. "
    f"{'주소는 ' + addr + '입니다. ' if addr else ''}"
    f"{'영업시간은 ' + hours + '입니다. ' if hours else ''}"
    f"{'평점은 ' + str(rating) + '점입니다. ' if rating else ''}"
    f"{desc + '. ' if desc else ''}"
)
```

Generate via the `text_to_speech` tool → save as an MP3 file:
- Convert OGG to MP3: `ffmpeg -i narration.ogg -c:a libmp3lame -b:a 64k narration.mp3`
- Check duration: `ffprobe -v error -show_entries format=duration ...`

### Video Composition (ffmpeg)

Create a concat file for the frame sequence, then compose:

```bash
# Build frame sequence (each with duration)
echo "file 'frame_000.png'
duration 3
file 'frame_001.png'
duration 4
file 'frame_002.png'
duration 3" > frames.txt

# Video from frames
ffmpeg -y -f concat -safe 0 -i frames.txt \
  -vf "fps=30,format=yuv420p" \
  -c:v libx264 -preset medium -crf 23 \
  -pix_fmt yuv420p temp_video.mp4

# Add narration
ffmpeg -y -i temp_video.mp4 -i narration.mp3 \
  -c:v copy -c:a aac -b:a 64k -shortest \
  -map 0:v:0 -map 1:a:0 output/final.mp4
```

### Complete Script Pattern

A single `auto_video.py` that:
1. Reads from the SQLite DB (given a place_id)
2. Generates frames with text overlays (PIL)
3. Outputs narration text for TTS generation
4. Concatenates + composes via ffmpeg
5. Produces a vertical 1080×1920 MP4 ready for upload

### Frame Sequence Convention (4-frame template)

| Frame | Content | Duration |
|-------|---------|----------|
| 1 | Title card: emoji + category + name + rating | 3s |
| 2 | Info: name, address, hours, price, rating, description | 4s |
| 3 | Tips: tip text + channel URL | 3s |
| 4 | (optional) Closing card: CTA + branding | 3-4s |

Total target: **9-14 seconds** (optimal for YouTube Shorts).

## Dailymotion Video Upload (via API)

Publish videos to Dailymotion as a secondary platform. **Critical: Dailymotion requires a user-level access token for uploads** — `client_credentials` (app token) only works for read operations.

### ⚠️ Rate Limits & Account Management

Dailymotion imposes per-account upload rate limits. The limit appears to be roughly **35 videos per day** per account (free tier). Once hit, the API returns:

```json
HTTP 403 Forbidden
{"error": {"code": 403, "message": "You reached your upload rate limit, please slow down.",
           "type": "access_forbidden", "error_data": {"reason": "upload_limit_exceeded"}}}
```

**This is a per-account (token) limit, not per-IP.** Rotating IPs or proxies alone won't help — you need multiple DM accounts.

#### Multi-Account Rotation Strategy

To scale past the daily limit, maintain a pool of DM accounts and rotate. **See `references/dm-batch-account-config.md` for the full batch-account setup pattern** covering 50+ account config management across three files, phone signup Turnstile bypass, and rotation logic. Key points:

- One API app (`client_id`/`client_secret`) serves unlimited user tokens — only username/password changes per account.
- Three config files must stay in sync: `app/config.py`, `dm_autobot.py`, `dm_auto_retry.py`.
- Use programmatic generation (Python list comprehensions) for 50+ entries, not hand-writing.
- Turnstile blocks automated signup → use phone-based manual creation via catch-all email domain.

#### Daily limit reset: The daily limit resets on a rolling 24h window from first upload. There's no way to check remaining quota via API (`upload_limit` field doesn't exist on the `/me` endpoint).

### ⚠️ Token Types

| Token Type | Grant | Can upload? | Use case |
|-----------|-------|-------------|----------|
| App token | `client_credentials` | ❌ No | Search, browse, read metadata |
| User token | `password` | ✅ Yes | Upload, publish, manage videos |

`client_credentials` returns `uid: null` — DM denies `/me` with "Can't use `me' with no user authenticated".

### Getting a User Token (Password Grant)

The DM account email and password are required. Use the raw API (not the SDK — it has bugs):

```python
import requests
resp = requests.post("https://api.dailymotion.com/oauth/token", data={
    "client_id": DM_API_KEY,
    "client_secret": DM_API_SECRET,
    "grant_type": "password",
    "username": "dm_account_email",
    "password": "dm_account_password",
    "scope": "manage_videos",
})
user_token = resp.json()["access_token"]
```

Valid scopes include: `read`, `write`, `delete`, `manage_videos`, `manage_comments`, etc. **There is NO `upload_videos` scope** — that scope doesn't exist. Use `manage_videos` for everything.

### Full Upload Flow

```python
# Step 1: Get upload URL
resp = requests.get("https://api.dailymotion.com/file/upload",
    headers={"Authorization": f"Bearer {user_token}"})
upload_url = resp.json()["upload_url"]

# Step 2: Upload file to DM servers
with open("video.mp4", "rb") as f:
    resp = requests.post(upload_url, files={"file": ("video.mp4", f, "video/mp4")})
hosted_url = resp.json()["url"]  # The hosted file URL

# Step 3: Create and publish video in one call
resp = requests.post("https://api.dailymotion.com/me/videos",
    headers={"Authorization": f"Bearer {user_token}"},
    data={
        "url": hosted_url,
        "title": "Video Title",
        "channel": "tv",
        "published": "true",
        "private": "false",
        "is_created_for_kids": "false",
    })
# Response: {"id": "xabc123", "title": "...", "channel": "tv", "owner": "x2zpwdc"}
video_id = resp.json()["id"]
```

Key notes:
- `POST /me/videos` creates AND publishes in one step when `published: "true"` is set
- External URLs are not allowed — DM must be able to reach the URL (use hosted file from Step 2)
- If the URL is external/unreachable, DM returns: `"The 'url' parameter is not reachable"`

### SDK Bug Fix (v0.2.5)

The `dailymotion` Python SDK v0.2.5 has a **bug**: `get_access_token()` crashes for `client_credentials` because it unconditionally accesses `self._grant_info['username']`. Fix by making username conditional:

```python
# In get_access_token(), replace:
'username': self._grant_info['username'],  # KeyError

# With:
if self._grant_type == 'password':
    params['username'] = self._grant_info['username']
    params['password'] = self._grant_info['password']
elif 'username' in self._grant_info:
    params['username'] = self._grant_info['username']
```

The SDK's `upload()` returns the hosted file **URL** (string), not a dict with `id`.

### Dailymotion vs YouTube Comparison

| Aspect | YouTube | Dailymotion |
|--------|---------|-------------|
| Auth complexity | OAuth 2.0 browser flow | API key + secret + password grant |
| Upload endpoint | Resumable upload API | POST upload_url + POST /me/videos |
| Python library | `google-api-python-client` | `dailymotion` (v0.2.5, has bugs) |
| Korea reach | Dominant | Minimal |

## Reference Files

- `references/credential-readiness.md` — Platform credential readiness checks for cron/headless runs
- `references/setup-guide.md` — Full OAuth setup walkthrough with Google Cloud Console screens
- `references/dailymotion-setup.md` — Dailymotion API key setup guide
- `references/video-generation.md` — DB→video slideshow pipeline with PIL + TTS + ffmpeg
- `references/dm-batch-account-config.md` — Multi-account (50+) DM config management
- `references/shorts-uploader.md` — YouTube Shorts uploader OAuth setup, headless flow, pitfall diagnostics
- `references/token-reauth-workflow.md` — YouTube OAuth token re-auth recovery: `youtube_oauth.py` OOB flow, step-by-step recovery from `invalid_grant` expiry, prevention strategies
- `references/headless-oauth-errors.md` — Complete headless OAuth error guide (403 test user, client_secret missing, Gemini 429s, key types that don't work, multi-project pitfalls)
- `references/drama-shorts-generation.md` — Drama shorts generation pipeline (Strategy C): audio-based drama detection, FFmpeg composition, text overlay, BGM integration
- `references/ai-content-workflow-danny-why.md` — Danny Why "Claude Code + YouTube" content automation pattern: edge-tts (free TTS), Playwright scroll capture, auto-captions SRT, WordPress integration with FAQPage schema. Adaptable for drama shorts pipeline (replace Amazon research with USADISK, replace TTS with BGM)
- `references/usadisk-download-pipeline.md` — USADISK drama download pipeline integration
- `references/dm-upload-v3-pipeline.md` — DM Upload Pipeline v3 (S3→Dailymotion): script location, state/state format, rate limit behavior, known issues (external URL always fails, rustfs delete unreliable)
- `templates/uploader.py` — Complete uploader script template with thumbnail/content gen
- `scripts/watch_and_upload.py` — Directory watcher for auto-upload
- `scripts/youtube_shorts_uploader.py` — Short-form video uploader (no thumbnail, batch/cron mode, track uploaded videos). Located at `/root/scripts/youtube_shorts_uploader.py`.
- `scripts/youtube_oauth_setup.py` — OAuth setup script (OOB flow for headless server). Located at `/root/scripts/youtube_oauth_setup.py`.
- `scripts/drama_shorts_generator.py` — Main shorts generator (5-scene vertical shorts with text overlays + BGM). Located at `/root/scripts/drama_shorts_generator.py`.
- `scripts/drama_audio_detector.py` — Audio-based drama segment detection (FFmpeg PCM → RMS peak analysis, no API key). Located at `/root/scripts/drama_audio_detector.py`.
- `scripts/upload_recipe_shorts.py` — Dedicated uploader for recipe/shopping shorts (kfood). Uploads 3 recipe shorts to @kpopinmyanmar with kstore.privseai.com description links. Respects already-uploaded log to avoid duplicates. Located at `/root/scripts/upload_recipe_shorts.py`.
