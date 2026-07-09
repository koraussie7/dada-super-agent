# DM Upload v3 — External URL JSON POST Fix (2026-06-10)

## Problem

`dm_upload_v3.py` used form-encoded POST (`curl -d url=...`) for Dailymotion's external URL upload:

```bash
# ❌ FAILS — "Invalid format (url required) for `url' parameter"
curl -s -X POST \
  -H "Authorization: Bearer ***" \
  -d "url=https://universe.privseai.com/s3/videos/%EC%8A%A4%EB%AA%A8%ED%82%B9%EA%B1%B4_E146_720p.mp4" \
  -d "title=스모킹건 E146 720p" \
  -d "channel=news" \
  -d "published=true" \
  -d "is_created_for_kids=false" \
  https://api.dailymotion.com/videos
```

**Root cause**: `curl -d` sends data as `application/x-www-form-urlencoded`. Already-URL-encoded characters in the video URL (`%EC%8A%A4...`) conflict with form encoding — curl does not handle them correctly, causing Dailymotion to reject the `url` parameter with "Invalid format".

## Fix: JSON POST

```bash
# ✅ WORKS
curl -s -X POST \
  -H "Authorization: Bearer ***" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://universe.privseai.com/s3/videos/%EC%8A%A4%EB%AA%A8%ED%82%B9%EA%B1%B4_E146_720p.mp4","title":"스모킹건 E146 720p","channel":"news","published":true,"is_created_for_kids":false}' \
  https://api.dailymotion.com/videos
```

## Script Changes (dm_upload_v3.py v3 → v3.1)

| Change | Detail |
|--------|--------|
| New function `_dm_post_json()` | POSTs JSON body instead of form-encoded data |
| `upload_to_dm_url()` now uses JSON | Passes `url`, `title`, `channel`, `published`, `is_created_for_kids` as JSON object |
| Fallback `upload_to_dm_multipart()` | Kept for when URL upload fails (rate-limited, etc.) |
| MAX_UPLOADS 3→5 | Increased batch size |
| UPLOAD_DELAY 10→15s | More conservative between uploads |

## DM Rate Limit (Daily Quota)

- **Limit**: ~4 uploads/day per account (UTC calendar day)
- **Confirmed 2026-06-10**: 4 uploads at 12:21, 12:22, 14:28, 14:29 UTC → rate-limited until next day
- **Cooldown handled**: Script checks daily upload count from `dm_upload_v3_state.json` and silently exits if >=4
- **External URL method does not bypass**: It's account-level, not bandwidth-level

## S3 URL Verification

The external URL endpoint `https://universe.privseai.com/s3/videos/{url_encoded_filename}` works:

```
HTTP/2 308 → location: https://dadatube.privseai.com/s3/videos/{url_encoded_filename}
HTTP/2 200 → serves video/mp4 file
```

Previously reported as "returning 404" — that was the bare directory listing (`/s3/videos/` with no filename). Individual file URLs work.
