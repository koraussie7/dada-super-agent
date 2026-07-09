# USADISK Drama Pipeline Run — 2026-06-09 03:53 UTC

## Scenario

Cron job triggered `usadisk_drama_download.py` (drama-only pipeline with inline HLS conversion).

## Filters

- **Date range**: 2026-06-07 to 2026-06-09 (last 48h)
- **Channels**: tvN(14), KBS Joy(16), XtvN(17), 웹드라마(18) + `드라마` keyword
- **Quality**: 720p only

## Candidates Found

- 4 drama candidates with 720p
- 3 new (unprocessed) — 1 was already in state from prior runs
- Max 3 per run (script caps at `[:3]`)

## Results

| # | Episode | Channel | MP4 | HLS | Status |
|---|---------|---------|-----|-----|--------|
| 1 | **벌거벗은 세계사 E258** (Episode 258, 2026-06-08) | tvN | 2,114 MB (2114495375 bytes) | 530 segs (~2,040 MB) | ✅ Fully processed — S3 HLS + MP4 uploaded, shorts generated, cleanup done |
| 2 | **프리한19 E523** | KBS Joy | 1,274 MB (1335403668 bytes) | 359 segs (~1,348 MB) | ⚠️ Downloaded + HLS transcoded, S3 uploads timed out (remote MinIO too slow) |
| 3 | Unknown 3rd candidate | — | — | — | Not reached in this run |

## Key Observations

### S3 endpoint change
The remote MinIO endpoint at `100.116.169.93:9000` (tailnet) replaced the previous local Docker MinIO at `127.0.0.1:9000`. The new endpoint has extremely low upload bandwidth (~110 KiB/s), making all but the most trivial S3 uploads hit the 600s timeout.

### Script continuation across restarts
The first run (foreground, 600s timeout) downloaded the 2.1GB tvN episode and fully transcoded HLS before being killed. The second run (background, PID 1122074) found the existing MP4 + HLS and:
- Skipped download (file existed)
- Skipped HLS transcode (`if playlist.exists()`)
- Uploaded HLS to S3 (succeeded — took ~9 min?)
- Uploaded MP4 to S3 (barely completed at ~570s)
- Ran shorts generator
- Cleaned up local files

### Shorts generator integration
- Script calls `~/scripts/drama_shorts_generator.py` via subprocess (600s timeout)
- Runs before `delete_local()` cleanup
- Episode 1 had shorts generated (confirmed by cleanup happening after)

### Remote MinIO vs local Docker
- The remote tailnet MinIO at `100.116.169.93:9000` uses different credentials (`loops-app` / `fe52e40bdd93e737fe511e81daf45bbd`) 
- Old local Docker credentials (`loops` / `RustFS_Loops_59074cc7c773`) are no longer valid
- This is NOT a container recreation scenario — it's a completely different MinIO server

### Filesystem facts
- `/root/usadisk_downloads` → `/mnt/usadisk-s3` (symlink)
- Local temp dir is on system disk (vda1, 240G)
- HLS serving dir: `/data/universe-videos/hls/`
- Both had content from prior episodes

### Script behavior at timeout
The script's `upload_to_s3()` catches `TimeoutExpired` and logs "❌ S3 upload timeout", returns False, and the caller handles gracefully:
```python
hls_ok = upload_to_s3(hls_dir_path, ...)
if not hls_ok:
    log(f"     ⚠️ HLS upload failed, keeping local")
# continues to MP4 upload, local copy, shorts generation, cleanup
```

### State file
- Location: `~/ott-project/data/drama_state.json`
- Only updated at the END of all candidate processing (line 546: `save_state(state)`)
- Not updated per-episode — a timeout mid-run loses ALL state progress
- State file timestamp was last modified 2026-06-08 13:14 UTC
