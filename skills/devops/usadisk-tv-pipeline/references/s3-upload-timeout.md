# S3 Upload Timeout — `rustfs` via Tailscale

Observed: June 2026 run. Pipeline v3 found 14 new 720p candidates, downloaded 1 (언더커버 셰프 Ep.4, 2.4 GB), but S3 uploads failed on all files due to timeout.

## Root Cause

`upload_to_s3()` in `~/usadisk_pipeline_225_v3.py` uses:

```python
result = subprocess.run(
    ["rclone", "copy", str(local_path), f"{S3_REMOTE}/",
     "--progress", "--stats-one-line", "--timeout", "30s"],  # ← too short
    capture_output=True, text=True, timeout=60  # ← too short
)
```

The `rustfs` remote targets `http://100.116.169.93:9000` (MinIO via Tailscale). Large video files (600 MB–2.4 GB) take longer than 30s (rclone) / 60s (Python) to upload over that link.

## Fix

Increase both timeouts in `upload_to_s3()`:

```python
result = subprocess.run(
    ["rclone", "copy", str(local_path), f"{S3_REMOTE}/",
     "--progress", "--stats-one-line", "--timeout", "600s"],
    capture_output=True, text=True, timeout=600
)
```

Or make timeouts scale with file size:

```python
size_mb = Path(local_path).stat().st_size / (1024 * 1024)
timeout_sec = max(120, int(size_mb / 5))  # 5 MB/s minimum
```

## Secondary Issue — Batch Upload of Accumulated Files

When S3 uploads fail, files accumulate in `~/usadisk_downloads/`. On the next run, the pipeline tries to re-upload every existing file **sequentially** before processing new downloads. With 28+ stale files and 60s per file timeout, this adds ~28 minutes of fruitless retries.

**Cleanup strategy**: After fixing the timeout, run a one-shot rclone copy of all local files:
```bash
rclone copy ~/usadisk_downloads/ rustfs:usadisk-videos/ --progress --timeout 600s
```
Then delete local copies:
```bash
find ~/usadisk_downloads -name '*.mp4' -delete
```

## Verification

After fix, run the pipeline and check:
1. File count in `~/usadisk_downloads/` decreases (successful upload → delete)
2. New files appear in S3 bucket:
   ```bash
   rclone ls rustfs:usadisk-videos/ --timeout 10s | grep -E "UNDERCOVER|undercover"
   ```
3. Pipeline summary shows S3 paths for uploaded files (not `null`)
