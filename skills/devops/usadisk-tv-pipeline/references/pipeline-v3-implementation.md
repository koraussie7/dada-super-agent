# USADISK Pipeline v3 — Implementation Reference

## Script: `/root/usadisk_pipeline_225_v3.py`

### Architecture

```
usadisk_pipeline_225_v3.py
├── load_token()         → JWT from ~/.usadisk_api_token.json
├── search_episodes()    → GraphQL GetEpisodes (5 categories, 48h window)
├── get_download_url()   → GraphQL PurchaseItem mutation (returns MinIO pre-signed URL)
├── download_file()      → HTTP stream download to local temp
├── upload_to_s3()       → rclone copy → rustfs:usadisk-videos/
├── delete_local()       → remove local temp file after successful upload
├── check_s3_exists()    → rclone ls → skip if already in S3
└── save_state()         → pipeline225_state.json (tracks S3 path, not local path)
```

### Key Behaviors

| Feature | Implementation |
|---------|---------------|
| **S3 dedup** | `check_s3_exists(fname)` runs `rclone ls rustfs:usadisk-videos/{fname}` before download |
| **Local file recovery** | If `~/usadisk_downloads/{file}` already exists, uploads to S3 then deletes |
| **Auto-cleanup** | `delete_local()` removes file after successful `upload_to_s3()` |
| **Rate limit** | Max 5 episodes per category, max ~16 per run |
| **Time filter** | Last 48 hours only (post-filter in Python via `releasedAt` timestamp) |
| **Categories** | 드라마, 예능, 뉴스, 시사교양, 웹드라마 |
| **Quality** | 720p only (filters API file list by `resolution == 720`) |

### S3 Integration

```python
# Upload to S3
subprocess.run(["rclone", "copy", str(local_path), f"{S3_REMOTE}/",
                "--progress", "--stats-one-line"], timeout=600)

# Check existence
subprocess.run(["rclone", "ls", f"{S3_REMOTE}/{fname}"], timeout=10)
```

Constants:
- `S3_REMOTE = "rustfs:usadisk-videos"`
- `S3_BASE_URL = "http://127.0.0.1:9000/usadisk-videos"`

### State File Schema

File: `~/ott-project/data/pipeline225_state.json`

```json
{
  "processed": {
    "EPISODE_ID": {
      "program": "프로그램명",
      "channel": "SBS",
      "category": "뉴스",
      "file": "파일명.mp4",
      "s3_path": "s3://usadisk-videos/파일명.mp4",
      "status": "downloaded",
      "timestamp": "2026-06-05T03:43:19+00:00"
    }
  },
  "last_run": "2026-06-05T04:10:15+00:00",
  "s3_bucket": "rustfs:usadisk-videos",
  "s3_endpoint": "http://127.0.0.1:9000"
}
```

### RustFS S3 Service

- Docker: `rustfs/rustfs:latest`
- Ports: 9000 (S3 API), 9002 (console)
- Credentials: `loops` / `RustFS_Loops_59074cc7c773`
- Rclone remote: `rustfs` (endpoint `http://127.0.0.1:9000`, provider `Other`)
- Other buckets: `loops`, `pixelfed`

### Common Commands

```bash
# Run pipeline (test)
cd /root && python3 usadisk_pipeline_225_v3.py

# Check S3
rclone ls rustfs:usadisk-videos/
rclone size rustfs:usadisk-videos/

# Check state
python3 -c "import json; d=json.load(open('/root/ott-project/data/pipeline225_state.json')); print(f'{len(d[\"processed\"])} processed, last run: {d.get(\"last_run\",\"?\")}')"

# Upload manually
rclone copy /path/to/file.mp4 rustfs:usadisk-videos/
```
