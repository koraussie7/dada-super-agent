# YouTube OAuth Setup Guide

## Prerequisites
- Google account
- Google Cloud project (free tier works)

## Step-by-step

### 1. Create Google Cloud Project
1. Go to https://console.cloud.google.com/
2. Click project dropdown → "New Project"
3. Name: e.g., "youtube-uploader"
4. Click "Create"

### 2. Enable YouTube Data API v3
1. In your project, go to "APIs & Services" → "Library"
2. Search "YouTube Data API v3"
3. Click "Enable"

### 3. Configure OAuth Consent Screen
1. Go to "APIs & Services" → "OAuth consent screen"
2. User type: "External" (or "Internal" if using Google Workspace)
3. App name: "Da Nang Uploader"
4. User support email: your email
5. Developer contact: your email
6. Scopes: Add `../auth/youtube.upload`, `../auth/youtube`
7. Test users: Add your email
8. Skip publishing (Testing mode is fine for personal use)

### 4. Create OAuth Client ID
1. Go to "APIs & Services" → "Credentials"
2. Click "Create Credentials" → "OAuth client ID"
3. Application type: "Desktop app"
4. Name: "Da Nang Uploader CLI"
5. Click "Create"

### 5. Download & Save
1. Click the download button (⬇) next to the new client ID
2. Save the JSON file as `client_secret.json` in your project directory

### 6. Run Authentication
```bash
python3 youtube_uploader.py --auth-only
```
- This opens a browser tab
- Sign in with your Google account
- Grant permissions
- Token is saved as `youtube_token.pickle`

### Token Management
- Token is persisted via Python pickle
- Auto-refreshes when expired
- No need to re-auth unless token is revoked
- Store `youtube_token.pickle` securely (contains refresh token)

## Troubleshooting

**"Access blocked: YOUTUBE_UPLOADER has not completed the Google verification process"**
→ You're using an unverified app. Click "Continue" → "Go to [your app name] (unsafe)" → proceed anyway.
→ Or add your email as a "Test user" in OAuth consent screen.

**"Error 403: Access Not Configured"**
→ YouTube Data API v3 not enabled. Go back to Step 2.

**"Invalid client" / "redirect_uri_mismatch"**
→ Make sure you downloaded the correct credentials type: "Desktop app" not "Web application".
