# S3 FUSE Mount Setup (rclone)

The USADISK pipeline saves all downloads directly to MinIO S3 via a persistent rclone FUSE mount.

## Mount Point

```
/mnt/usadisk-s3/  →  rustfs:usadisk-videos/  (MinIO bucket)
```

## Systemd Service

**File**: `/etc/systemd/system/rclone-usadisk-s3.service`

Mounts automatically on boot. Uses `Type=forking` with `--daemon` flag.

```ini
[Unit]
Description=rclone mount for USADISK S3 (usadisk-videos)
After=network-online.target

[Service]
Type=forking
ExecStartPre=/bin/mkdir -p /mnt/usadisk-s3
ExecStart=/usr/bin/rclone mount rustfs:usadisk-videos/ /mnt/usadisk-s3 \
    --allow-other --daemon \
    --dir-cache-time 10m --vfs-cache-mode writes \
    --vfs-cache-max-size 2G --vfs-cache-max-age 60m \
    --buffer-size 64M --timeout 60s --retries 3 \
    --log-level INFO --log-file /var/log/rclone-usadisk-s3.log
ExecStop=/bin/fusermount -u /mnt/usadisk-s3
Restart=on-failure
RestartSec=10
```

```bash
systemctl enable rclone-usadisk-s3.service
systemctl start rclone-usadisk-s3.service
```

## VFS Cache Mode

Uses `--vfs-cache-mode writes` — small files write directly to S3, large files buffer locally first and upload asynchronously. Cache lives in `~/.cache/rclone/vfs/`.

## Updates to Scripts

When the S3 mount was introduced (2026-06-12), all download scripts had their `DOWNLOAD_DIR` changed from `~/usadisk_downloads` to `/mnt/usadisk-s3`. The redundant `upload_to_s3()` and `delete_local()` steps were removed since files already land on S3.

**Scripts updated** (11 total):

- `/root/usadisk_pipeline_225_v3.py` — main 225 pipeline
- `/root/usadisk_drama_download.py` — drama pipeline
- `/root/scripts/drama_shorts_generator.py` — shorts generator
- `/root/scripts/check_downloads.py` — download checker
- `/root/.hermes/scripts/dm_uploader.py` — DM uploader
- `/root/run_pipeline225.py` — pipeline runner
- `/root/usadisk_dl.py` — direct download utility
- `/root/pipeline225_finalize.py` — state finalizer
- `/root/pipeline225_search.py` — episode search
- `/root/pipeline225_run.py` — pipeline executor
- `/root/match_state.py` — state matcher

## Known Issue: MinIO 503 on Large Files

MinIO at `100.116.169.93:9000` returns 503 ServiceUnavailable on `CreateMultipartUpload` for files over ~500MB. This is a MinIO server issue on the 110 server. Workaround: files under 500MB upload fine via FUSE cache; larger files may need manual upload or MinIO restart (`ssh 185.55.240.110 "docker restart minio"`).
