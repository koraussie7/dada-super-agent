# Pipeline Configuration Changes (2026-06-12)

## DM Upload — Drama Only

The DM upload pipeline (`usadisk_pipeline_225_v3.py`) was restricted to drama-only.

Changes made:
- **`CATEGORY_SEARCHES`** reduced to only: `드라마` and `웹드라마`
- Removed categories: 예능, 뉴스, 시사교양
- `categories` list in `main()` also reduced

To modify: edit `CATEGORY_SEARCHES` dict and `categories` list in `/root/usadisk_pipeline_225_v3.py`.

## MinIO S3 Upload Retry

MinIO (`rustfs:usadisk-videos/` via Tailscale `100.116.169.93:9000`) occasionally returns **503 ServiceUnavailable** for PUT operations while GET/list work fine.

### Behavior when MinIO is down:
1. Videos stay in `/data/universe-videos/` (local fallback)
2. `S3 Pending Upload Retry` cron job runs every 5 minutes
3. Script tests health via `rclone copy` of a small health-check file
4. When healthy, uploads all pending `.mp4`/`.webm` files
5. After successful upload, deletes local file

### Files:
- Upload script: `~/.hermes/scripts/s3-upload-pending.sh`
- Cron: `hermes cron list` → `S3 Pending Upload Retry`

### Manual retry:
```bash
bash ~/.hermes/scripts/s3-upload-pending.sh
```
