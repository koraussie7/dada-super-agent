# Drama Pipeline Run — 2026-06-14 03:08 UTC

## Scenario

Cron job triggered `usadisk_drama_download.py`. One new candidate found: tvN 놀라운 토요일 Ep.421 (1,875 MB). Two attempts — first killed by 600s foreground timeout, second succeeded after patching DOWNLOAD_DIR to skip the dead S3 mount.

## Candidate

| Channel | Program | Episode | Size | Segments | Duration |
|---------|---------|:-------:|:----:|:--------:|:--------:|
| tvN | 놀라운 토요일 | Ep.421 | 1,875 MB | 66 | ~11 min (10s segments) |

## Timeline

| Time (UTC) | Event |
|------------|-------|
| 03:08:58 | First run starts — DOWNLOAD_DIR=`/mnt/usadisk-s3` (fuse mount to dead MinIO) |
| 03:08–03:18 | Download crawls at ~2.3 MB/s through dead fuse mount — 1,355/1,875 MB (72%) |
| 03:18:58 | **First run timed out** at 600s — killed mid-download |
| 03:24:42 | Patched DOWNLOAD_DIR to `/root/usadisk_downloads` (local disk), re-run |
| 03:24–03:32 | Download completes at ~4.3 MB/s — 1,875 MB ✅ |
| 03:32–03:34 | FFmpeg HLS transcode (c stream copy) — 66 segments, VOD playlist ✅ |
| 03:34:42 | **Second run timed out** at 600s — but HLS transcode had already finished |
| 03:35 | Manual recovery: copy HLS to `/data/universe-videos/hls/놀라운_토요일_E421/` |
| 03:35 | S3 upload attempted → failed: remote MinIO disk full (`No space left on device`) |
| 03:35 | State updated: `TVN.놀라운토요일-421` added with local-serving status |
| 03:47 | DOWNLOAD_DIR reverted to `/mnt/usadisk-s3` for future runs |
| 03:47 | shorts generator ran partially (disk pressure) |

## Key Discovery — Remote S3 Architecture

The MinIO endpoint is **not** localhost. The rclone config (`rustfs:` remote) points to:

```
endpoint: http://100.116.169.93:9000
```

This is a **Tailscale peer** (`buldak747@` on Linux). The previous `127.0.0.1:9000` endpoint only works when the local Docker MinIO container is running (which it is not — the remote machine hosts MinIO).

Tailscale status: `100.116.169.93  p2p  buldak747@  linux  active; direct 185.55.240.110:41641`

The connection is direct (not relayed). Ping succeeds, but the MinIO service itself returns 503.

## MinIO Disk Full — Root Cause Confirmed

The `rclone copy` error gives the definitive cause:

```
operation error S3: PutObject, exceeded maximum number of attempts, 1,
https response error StatusCode: 500, RequestID: , HostID: ,
api error InternalError: Io error: No space left on device (os error 28)
```

MinIO on the Tailscale peer at `100.116.169.93` has its storage volume completely full.

## DOWNLOAD_DIR Patching Workaround

When S3 is down (503 / disk full / unreachable), the fuse mount `/mnt/usadisk-s3` becomes a bottleneck because rclone's VFS cache tries to flush every write to the dead remote.

**Workaround: patch the script to write to local disk:**

```python
# In the script, change:
DOWNLOAD_DIR = "/mnt/usadisk-s3"           # slow — dead fuse mount
# To:
DOWNLOAD_DIR = "/root/usadisk_downloads"    # fast — local disk
```

After the run, revert the change so the script returns to its expected state. The state file tracks HLS that was served locally so the next run won't re-download.

## Performance Comparison

| Metric | First Run (via fuse mount) | Second Run (local disk) |
|--------|:--------------------------:|:-----------------------:|
| Download speed (avg) | ~2.3 MB/s | ~4.3 MB/s |
| Time for 1,875 MB | ~600s (timed out at 72%) | ~460s (completed) |
| HLS transcode | N/A (never started) | ~120s (completed before timeout) |

The ~2× speed difference comes from avoiding the fuse mount's VFS cache flush overhead to the dead remote.

## Local Disk Alert

At run time, `/dev/vda1` was at **230G / 232G (99%)**. Major consumers:
- `/root/.cache/rclone/` — 26 GB (VFS cache for dead mount)
- `/root/usadisk_downloads/` — 33 GB (accumulated downloads)
- `/data/universe-videos/hls/` — 21 GB (HLS serving dir)

The 26 GB rclone VFS cache is especially problematic — it accumulates data from writes to the dead S3 mount that can never be flushed. If S3 stays down, periodic cleanup of the VFS cache is needed:

```bash
systemctl stop rclone-mount-usadisk  # or fusermount -uz /mnt/usadisk-s3
rm -rf /root/.cache/rclone/vfs/rustfs/*
systemctl start rclone-mount-usadisk  # or remount
```

## State Before/After

| Metric | Before | After |
|--------|:------:|:-----:|
| Processed entries | 18 | 19 |
| Last run | 2026-06-13 | 2026-06-14 |

New entry:
```json
"TVN.놀라운토요일-421": {
  "program": "놀라운 토요일",
  "channel": "tvN",
  "episode": "421",
  "status": "HLS served locally (S3 MinIO disk full - no space left), MP4+HLS local at /root/usadisk_downloads/",
  "timestamp": "2026-06-14T03:35:00+00:00"
}
```

## Notes for Next Run

1. The state file now has 19 entries — next run will skip this episode
2. S3 upload will continue to fail until the remote MinIO disk is cleared
3. Local disk is critically full — VFS cache cleanup is urgent
4. If S3 stays down and the script times out, the HLS subprocess often completes before the kill signal — always check `playlist.m3u8` for `#EXT-X-ENDLIST` before re-running
