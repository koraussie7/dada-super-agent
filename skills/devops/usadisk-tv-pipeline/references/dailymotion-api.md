# Dailymotion External URL Upload API Reference

Source: https://developers.dailymotion.com/docs/upload-videos (2026-05-26)

## Core Principle

> "If your video already has an external url, you don't need to upload it to our servers: you can directly use this url as the video source. Therefore, we invite you to directly go to the step 'Create the video' and use your external URL as url value."

Skip steps 2 (Get upload URL) and 3 (Upload the video). Go straight to step 4.

## Step 4: Create and Publish the Video (External URL)

```
POST https://api.dailymotion.com/user/<CHANNEL_ID>/videos
Authorization: Bearer ${USER_ACCESS_TOKEN}
Content-Type: application/x-www-form-urlencoded     ← NOT application/json
```

### Mandatory Fields

| Field | Value | Notes |
|-------|-------|-------|
| `url` | `https://your-server.com/video.mp4` | Publicly accessible URL |
| `published` | `true` / `false` | Published ≠ public. Use `private` param. |
| `title` | String | Video title |
| `is_created_for_kids` | `true` / `false` | **Mandatory** (COPPA/GDPR) |
| `channel` | String | One of DM channel IDs (e.g. `tv`, `videogames`) |

### Optional Fields

| Field | Notes |
|-------|-------|
| `private` | `true` = unlisted (only accessible via direct link) |
| `description` | Video description |
| `tags` | Comma-separated tags |

### Response (success)

```json
{
    "id": "x8abc123",           ← DM video ID
    "title": "My Video Title",
    "channel": null,
    "owner": "OWNER_ID"
}
```

### Response (app token — without user context)

```json
{
    "error": {
        "code": 400,
        "message": "Can't use 'me' with no user authenticated"
    }
}
```

## Step 1: Authentication

User-level OAuth token required. Scopes needed:

| API Key Type | Scope |
|-------------|-------|
| Public API key | `manage_videos` |
| Private API key | All permissions in 'Manage videos' toggled ON |

### Methods

1. **Password grant** (if you know DM password):
   ```
   POST https://api.dailymotion.com/oauth/token
   grant_type=password
   client_id=<ID>
   client_secret=<SECRET>
   username=<DM-EMAIL>
   password=<DM-PASSWORD>
   scope=manage_videos
   ```
   ⚠️ **Password grant often fails with "Invalid credentials"** even with valid credentials because:
   - The DM Developer App must have **password grant type enabled** (default: disabled)
   - The DM account email must be **verified** first
   - If the app was created without checking "password grant", it will always reject password auth
   - Error response: `{"error": "invalid_grant", "error_description": "Invalid credentials."}`
   - To fix: either enable password grant in the developer app dashboard, or use authorization code flow

2. **Authorization code flow** (browser redirect):
   - Redirect user to DM auth page
   - User approves
   - Callback with code
   - Exchange code for token

3. **Client credentials** (app-level only — ✗ insufficient for uploads):
   - Returns token with `scope: manage_videos` but `uid: null`
   - Can't create videos because no user context

## CHANNEL_ID

The `<CHANNEL_ID>` in the URL is the Dailymotion channel/account ID (not the username). For a user channel, it's typically the user's DM ID (numeric string). Found via:
```
GET https://api.dailymotion.com/user/me?fields=id
Authorization: Bearer ${USER_TOKEN}
```

## App Credentials (ontvkorea)

```
Client ID:     218c6f92adb957144f34
Client Secret: e1f6924c62a84c25b3a9eae8f7b5da781595b71a
```

## ⚠️ GIT SAFETY

Never commit DM credentials to git. Keep them in environment variables or local files outside git repos.
