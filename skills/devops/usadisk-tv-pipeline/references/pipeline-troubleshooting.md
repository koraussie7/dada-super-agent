# USADISK Pipeline Troubleshooting

## S3 Upload Timeout (rclone → remote MinIO)

The v3 pipeline uses `rclone copy` with `--timeout 30s` for S3 backup. This is **too short** for multi-GB video files uploaded to the remote Tailscale MinIO endpoint (`100.116.169.93:9000`). Files >500MB routinely time out.

**Fix**: Increase `--timeout` to `300s` (5min) or `600s` (10min) in `/root/usadisk_pipeline_225_v3.py` line ~196:
```python
--timeout", "30s"  →  --timeout", "300s"
```
Or use `--tpslimit 10` + `--checkers 4` to throttle concurrency rather than raise timeout.

## Dailymotion Upload Rate Limit

After 2–3 successive uploads, Dailymotion returns:
> `You reached your upload rate limit, please slow down.`

This is a per-account daily/sliding-window quota. The pipeline continues gracefully (DM upload skipped/failed), but subsequent videos are not uploaded to DM.

**Mitigations**:
- Add a `time.sleep(60)` between DM uploads in the script.
- Stagger uploads across multiple DM accounts (one per ~4 uploads).
- Accept the limit: DM upload is best-effort; S3 backup is the reliable path.

## Slow Download Speeds

Usadisk CDN downloads can be very slow — observed **8–10 MB/min** (≈150 KB/s) for some files. A 2.4 GB file takes 30+ minutes. This is a server-side constraint.

**Implications**:
- Pipeline runtime can exceed **1–2 hours** for 10–16 episode batch.
- Set background mode + `notify_on_complete=true` when running as cron.
- Set generous curl timeout: `--max-time 1800` (already configured in the v3 script).

## S3 Remote Endpoint

The `rustfs:` rclone remote points to `endpoint = http://100.116.169.93:9000` — a Tailscale IP on a different machine. When Tailscale is down or the remote MinIO is unreachable:
- `rclone lsf` may still succeed (from local cache).
- `rclone copy` will hang until `--timeout` fires.
- The script keeps local files on S3 failure, so disk usage grows.

**Check connectivity**:
```bash
rclone lsd rustfs: 2>&1  # lists buckets (may use cached listing)
rclone lsf rustfs:usadisk-videos --timeout 10s 2>&1  # lists files
curl -sI http://100.116.169.93:9000/ --connect-timeout 5 2>&1
```

## DM Token Expiry During Long Runs

The v3 pipeline reads the DM access token from `DM_USER_TOKEN` env var. The token is a short-lived credential (~10-15 min validity). In a full batch (10+ items, 1-2 hour runtime), the token can expire before all uploads finish.

**Signs**:
- Early uploads succeed (`✅ DM upload OK: ...`)
- Later uploads fail with `⚠️ DM upload skipped/failed`
- After the run, token validation returns HTTP 401

**Script has credentials** (DM_USERNAME/DM_PASSWORD at top of `usadisk_pipeline_225_v3.py`) but `get_dm_token()` currently reads only from `DM_USER_TOKEN` env var — no auto-refresh. To fix, refresh the token via password grant when a 401 is detected, or set a fresh env var before each run.

## 600s Cron Timeout

The default cron terminal timeout is **600 seconds** (10 min). A full pipeline run (5 categories, 10-16 episodes) routinely exceeds this:
- Download: 30+ min for multi-GB files at 8-10 MB/min
- DM upload: 2-5 min per file
- S3 upload: varies with file size and remote MinIO availability

**Mitigations**:
- Run with `background=true notify_on_complete=true` rather than foreground terminal
- Reduce batch size by narrowing categories or setting a lower per-category limit
- Accept partial runs: each invocation processes as many as it can before timeout

## Leftover File Cleanup

### v2 pipeline (`~/usadisk_downloads/`)
When S3 upload fails (timeout/503) in v2, the pipeline keeps local files in `~/usadisk_downloads/`. After repeated runs, this directory can accumulate **20+ GB** of orphaned files.

### v3 pipeline (`/mnt/usadisk-s3/`)
The v3 pipeline downloads directly to `/mnt/usadisk-s3/` (the rclone S3 mount at `DOWNLOAD_DIR`). When the 600s cron timeout hits mid-download:
- A **partial/incomplete file** remains at `/mnt/usadisk-s3/<filename>.mp4`
- The file is NOT uploaded to Dailymotion and NOT registered in `dm_upload_state.json`
- **Cleanup**: Delete partial files from `/mnt/usadisk-s3/` manually. Do NOT leave them — they appear as valid S3 objects but are corrupt/incomplete.
- Partial file size: check `ls -lh /mnt/usadisk-s3/*.mp4` and compare with the size of a known-good episode in a similar category.

**Check v2 download dir** (`~/usadisk_downloads/`):
```bash
du -sh ~/usadisk_downloads/   # total size
ls -lhS ~/usadisk_downloads/*.mp4 | head  # biggest offenders
```

**Check v3 download dir** (`/mnt/usadisk-s3/`):
```bash
ls -lhS /mnt/usadisk-s3/*.mp4 | head  # check all files; any with suspiciously-small size are partials
```

**Manual cleanup (v2)** (after verifying S3 contents):
```bash
# Dry-run: list files that exist in S3
for f in ~/usadisk_downloads/*.mp4; do
  rclone ls rustfs:usadisk-videos/"$(basename "$f")" --timeout 10s && echo "  → CAN DELETE: $f"
done
# Actually delete (after verifying)
# rm ~/usadisk_downloads/<confirmed-s3-files>
```

**Manual cleanup (v3)** (partial downloads at `/mnt/usadisk-s3/`):
```bash
# Identify files with abnormally small sizes (likely partial from timeout)
ls -lhS /mnt/usadisk-s3/*.mp4 | head
# Check DM state: grep filename ~/.hermes/data/dm_upload_state.json
# File not in DM state + suspiciously small = partial → delete
rm -f /mnt/usadisk-s3/<filename>
```

## Verifying State After Timeout

When the pipeline times out before reaching `save_state()`:
1. **DM state**: Check `~/.hermes/data/dm_upload_state.json` (written per-file, so it's always up to date)
2. **Pipeline state**: Check `~/ott-project/data/pipeline225_state.json` — entries from this run are MISSING
3. **Local files**: Check `~/usadisk_downloads/` — any file that exists here after the run is unprocessed (DM/S3 incomplete)
4. **S3 contents**: `rclone ls rustfs:usadisk-videos/ --timeout 30s` to see what's actually on S3

To manually add completed entries to the pipeline state after a timeout, read `dm_upload_state.json` for recently-timestamped entries matching the run's time window and append them to `pipeline225_state.json`'s `processed` dict.
