# MinIO S3 Disk-Full Pattern

## Symptom

```
Failed to copy: operation error S3: PutObject, exceeded maximum number of attempts, 1,
https response error StatusCode: 500, RequestID: , HostID: ,
api error InternalError: Io error: No space left on device (os error 28)
```

Detected by `s3_healthy()` in the pipeline scripts, which parses `rclone` stderr for
"no space left" / "disk full" and returns `False`.

## Recurrence

This is a chronic problem — the MinIO volume (~120GB) fills up every ~2-3 days.
The state file (`~/ott-project/data/pipeline225_state.json` or
`~/ott-project/data/drama_state.json`) carries entries with status like:
- `HLS served locally (S3 MinIO disk full)`
- `HLS served locally (S3 minio disk full - no space left)`
- `HLS served locally (S3 rustfs offline)`

## Pipeline Behavior When Full

When `s3_healthy()` returns `False` (or S3 upload fails with 500 InternalError):

1. **All S3 uploads are skipped** — both HLS directory and MP4 file
2. **HLS local-serving copy succeeds** — `cp -r ~/usadisk_downloads/hls/{name}/ /data/universe-videos/hls/{name}/`
3. **Shorts generation continues** — `drama_shorts_generator.py` runs on local MP4
4. **Local files are preserved** — MP4 stays in `~/usadisk_downloads/`, HLS stays in `~/usadisk_downloads/hls/{name}/`
5. **State recorded** with status describing the S3 failure reason
6. **Skipped episodes** (already in S3 from prior runs) are still detected by `check_s3_exists()` and handled

## Clearing Space

```bash
# Check MinIO usage
rclone size rustfs:usadisk-videos/

# List oldest/largest content
rclone ls rustfs:usadisk-videos/ | sort -k1 -n | head -20

# Remove old content (pick aged folders)
rclone purge rustfs:usadisk-videos/Old_Show_Name_E12_720p
# Or delete specific file:
rclone delete rustfs:usadisk-videos/Old_Show_Name_E12_720p.mp4
```

## Cascading Risk

When S3 stays full for multiple pipeline runs, local disk (`/dev/vda1`, 232G) fills up
as downloads accumulate without S3 offload. At ~2.5GB per drama episode + HLS segments,
~20 episodes exhaust the 65GB headroom. Monitor with `df -h /`.

## Mitigation Ideas (not yet implemented)

- Auto-expire old content in MinIO (e.g. >30 days via cron + rclone)
- Add S3 volume alerting (check usage before each pipeline run)
- Offload S3 to external object storage provider
