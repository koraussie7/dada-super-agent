# USADISK → DM Upload v3 — S3 External URL (June 2026)

**DM upload is a SEPARATE standalone script from the USADISK pipeline.** The USADISK pipeline only handles: download → S3 → delete local. DM upload is handled independently by `dm_upload_v3.py` which reads from S3 via external URL.

## Architecture

```
USADISK v3 pipeline (cron every 4h)
  → Download → S3 → delete local (NO DM upload here)

dm_upload_v3.py (cron every 2h, independent)
  S3 file (rustfs:usadisk-videos/)
    → Generate external URL: https://universe.privseai.com/s3/videos/{filename}
    → POST to Dailymotion API with url=external_url (no local download, ~3s)
    → On success: delete file from S3
    → Track state in dm_upload_state.json
```

## Script

**Path**: `/root/.hermes/scripts/dm_upload_v3.py`

### Flow (no local download)

1. `s3_list_files()` — List all .mp4 in S3 via `rclone lsjson`
2. `load_state()` — Read `/root/.hermes/data/dm_upload_state.json`
3. Filter files already processed or failed >3 times
4. For each new file:
   a. Build external URL: `https://universe.privseai.com/s3/videos/{quote(filename)}`
   b. `POST https://api.dailymotion.com/videos` with `url={external_url}`, `title`, `channel`, `published=true`
   c. On success → save to state → delete from S3 via `rclone deletefile`
   d. On rate limit → record timestamp, stop (cooldown 10min)
   e. On other error → increment retry, save to failed
5. Max 5 files per run to avoid rate limits

### Performance

- ~3 seconds per file regardless of size (DM fetches from S3 directly)
- 5 files per run = ~15 seconds total wall time
- No local disk I/O for the actual file transfer

### Token Management

Same 3-tier resolution as the main pipeline:
1. `DM_USER_TOKEN` env var (verified via `GET /me`)
2. Password grant (client_id + client_secret + username + password)
3. Falls back silently — returns None if all fail

### State File

`/root/.hermes/data/dm_upload_state.json`:
- `processed`: dict of `{filename: {dm_id, dm_url, title, channel, registered_at}}`
- `failed`: dict of `{filename: {retry_count, last_error, last_attempt}}`
- `last_rate_limit`: timestamp of last rate limit (for cooldown)

The state file is SHARED between the USADISK pipeline and the DM upload script — if the pipeline uploaded a file directly, the DM script skips it.

## Comparison: v2 vs v3

| Aspect | v2 (dm_upload_v2.py) | v3 (dm_upload_v3.py, CURRENT) |
|--------|---------------------|------------------------------|
| Source | S3 (download local) | S3 (external URL, no download) |
| DM method | Multipart file upload | External URL registration |
| Speed | 615MB in ~9s + S3 download time | Any size in ~3s |
| Disk I/O | Download S3 → temp → delete | None |
| State file | `dm_upload_state.json` | Same (shared) |
| S3 cleanup | After upload | After registration |
| Cron | Was every 2h (old) | Every 2h (current, job `d65027a361b7`) |
| Script | `/root/.hermes/scripts/dm_upload_v2.py` | `/root/.hermes/scripts/dm_upload_v3.py` |

## Quick Commands

```bash
# Run manually
export DM_USER_TOKEN="<token>"
cd /root/.hermes/scripts && python3 dm_upload_v3.py

# Check DM state
python3 -c "import json; s=json.load(open('/root/.hermes/data/dm_upload_state.json')); print(f'DM: {len(s[\"processed\"])} processed, {len(s[\"failed\"])} failed, last: {s.get(\"last_run\",\"?\")}')"

# Check S3 backlog
rclone ls rustfs:usadisk-videos/ | wc -l
```

## Why External URL is Better

The old v2 approach downloaded each file from S3 to a temp directory (slow, ~12MB/s from localhost S3), then uploaded the file to DM via multipart POST. For a 2.3GB file, that's:
- S3 download: ~3 min
- DM upload: ~30s  
- Total: ~3.5 min per large file

With v3 external URL approach:
- DM fetches directly from S3 via universe.privseai.com: ~3s
- No local disk I/O
- No temp file management

