# DM Upload Pipeline v3 (S3 → Dailymotion)

Completes the USADISK→DM pipeline: takes `.mp4` files already staged in S3 (`rustfs:usadisk-videos/`) and publishes them to Dailymotion as external URL uploads, falling back to multipart download+upload.

## Architecture

```
USADISK pipeline225.py → S3 (rustfs:usadisk-videos/) → dm_upload_v3.py → Dailymotion
```

## Script Location & Files

| Resource | Path |
|----------|------|
| Pipeline script | `/root/.hermes/scripts/dm_upload_v3.py` |
| State (uploaded/failed tracking) | `/root/.hermes/data/dm_upload_v3_state.json` |
| Log | `/root/.hermes/scripts/dm_upload_v3.log` |

## Flow

1. **Auth**: Password grant via DM API (`client_id`/`client_secret`/`username`/`password`) → user-level `access_token` with `manage_videos` scope. Hardcoded credentials (`buldak747@gmail.com` / `Interpia_3337`).
2. **S3 listing**: `rclone lsjson rustfs:usadisk-videos/` → filters `.mp4` files
3. **State check**: Skips files already in `uploaded` map or `failed` map with `retry_count >= 3`
4. **Daily limit check**: Max 4 uploads/day per DM account. Returns `[SILENT]` if limit reached.
5. **External URL attempt** (primary): `POST /videos` with `{"url": "https://universe.privseai.com/s3/videos/{encoded_name}", "title": ..., "channel": ..., "published": true}` — **always fails** because DM rejects external URLs with "Invalid format" or silently returns non-JSON responses.
6. **Fallback multipart** (effective path): Download from S3 to `/tmp/dm-uploads/` via `rclone copyto`, then `POST /videos` with `-F file=@local_path`.
7. **Cleanup on success**: `rclone deletefile rustfs:usadisk-videos/{name}` → then remove local temp file.
8. **Rate limit handling**: On 403/429, records `last_rate_limit` timestamp → cool down 10min (short) or 60min (long/daily quota). Stops entire batch immediately.

## Rate Limits

- **Daily cap**: ~4 video uploads/day per DM account (free tier, observed). Rolling 24h window from first upload.
- **No API to check remaining quota**: The error on the 5th+ upload is the only signal.
- **Cooldown logic in script**: 600s short cooldown between batches, 3600s cooldown if rate limit persists.
- **Retry exhaustion**: Failed files get `retry_count` incremented and are abandoned after 3 retries.

## Known Issues

### 1. External URL upload always fails
The `_dm_post_json()` curl-based POST with JSON body consistently returns responses that are either non-JSON or lack both `id` and `error` keys, causing the error message to be `"unknown"`. Every upload takes the fallback path. Root cause not yet diagnosed — could be curl header/encoding issue, DM API version change, or the `universe.privseai.com` URL not being reachable by DM servers.

### 2. `rclone deletefile` unreliable on rustfs remote
After successful multipart upload, the script calls `rclone deletefile` which returns exit code 0 but the file **remains in S3**. This affects all files uploaded via the v3 pipeline. As of 2026-06-14, 5 uploaded files (~3.8 GB total) linger in `rustfs:usadisk-videos/` after being marked deleted in logs. This is a characteristic of the `rustfs` rclone remote type — it may not support the deletefile operation despite reporting success.

**Workaround**: Manual cleanup via the rustfs server or an alternative rclone remote config.

### 3. Files > 2GB skipped
The script silently marks files over 2000 MB as `retry_count=3` (exhausted) without attempting upload, because the `universe.privseai.com` serving URL would time out for very large files.

## State File Format

```json
{
  "uploaded": {
    "<filename>.mp4": {
      "dm_id": "xabc123",
      "dm_url": "https://www.dailymotion.com/video/xabc123",
      "title": "...",
      "channel": "news|tv|fun",
      "size_mb": 1631.7,
      "time": "2026-06-06 05:22:14"
    }
  },
  "failed": {
    "<filename>.mp4": {
      "retry_count": 3,
      "last_error": "rate_limit (You reached your upload rate limit...)",
      "last_attempt": "2026-06-11T01:11:15.602714+00:00"
    }
  },
  "last_rate_limit": "2026-06-13T14:07:43.544987+00:00"
}
```

## Channel Mapping

Derived from filename keywords via `_guess_channel()`:
- `드라마`, `drama`, `특집` → `"tv"`
- `예능`, `연애`, `참견` → `"fun"`
- Everything else → `"news"`

## Cron Integration

Runs periodically as a Hermes cron job. On finding no new files, prints `[SILENT]` to suppress delivery. The job status is determined by the summary line:
- `업로드: N개, 실패: 0개` → success, files uploaded
- `[SILENT]` → nothing to do (normal)
- `rate_limit: N개` → hit rate limit, will retry after cooldown

## Verification

Check last run in the log:
```bash
tail -5 /root/.hermes/scripts/dm_upload_v3.log
```

Check current state:
```bash
python3 -c "import json; s=json.load(open('/root/.hermes/data/dm_upload_v3_state.json')); print(f'Uploaded: {len(s[\"uploaded\"])}, Failed: {len(s[\"failed\"])}, Last RL: {s.get(\"last_rate_limit\", \"-\")}')"
```

Check S3 files remaining:
```bash
rclone lsjson rustfs:usadisk-videos/ | grep -c '\.mp4'
```
