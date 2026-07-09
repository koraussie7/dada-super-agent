# RustFS Container Recreation — 2026-06-08 Data Loss Incident

## Timeline

| Time (UTC) | Event |
|------------|-------|
| 2026-06-08 ~04:39 | `dm_upload_v3_fixed.py` (nsenter+boto3) ran successfully — 3 files uploaded to DM (전국네트워크뉴스, AI 드라마 부활수업 E2/E1) |
| 2026-06-08 05:00 | AI 드라마 부활수업 E9 download OK, DM upload started (166 MB) |
| 2026-06-08 07:09–12:43 | Original `dm_upload_v3.py` (rclone) runs 4 times → all time out (can't reach container MinIO) |
| **2026-06-08 11:29** | **`rustfs-container` RECREATED** — `docker inspect` shows `Created: 2026-06-08T11:29:20Z` |
| 2026-06-08 12:49 | Both `dm_upload_v3.py` (rclone) and `dm_upload_v3_fixed.py` (nsenter+boto3) fail — credentials invalid, volume empty |

## Detection Snippet

```bash
# 1. Container recreated recently?
docker inspect rustfs-container --format 'Created: {{.Created}}'
# → Created: 2026-06-08T11:29:20Z  ← this should be days old, not hours

# 2. Volume empty?
docker volume inspect rustfs-data --format '{{.CreatedAt}}'
ls -la /var/lib/docker/volumes/rustfs-data/_data/
# → Only .rustfs.sys/ (80K) — no bucket data

# 3. Credentials invalid?
timeout 5 rclone lsd rustfs:usadisk-videos/ 2>&1
# → InvalidAccessKeyId

# 4. Alternative volumes?
docker volume ls | grep rustfs
# → rustfs-data (empty, new)
# → compose_rustfs_data (also empty — no backup)
```

## Data Loss Impact

**Lost (never uploaded to DM, not in S3 after recreation):**
- AI 드라마 - 부활수업_E9_720p.mp4 (166 MB — DM upload was interrupted)
- KBS 뉴스 9_1780308000_720p.mp4 (0 byte — empty file, was already in failed state)
- MBC 뉴스데스크_1780308000_720p.mp4 (0 byte — empty file)
- ~40+ other files that were listed on 2026-06-08 04:39 run (77 files total, 5 uploaded, remaining 72 lost)
- Files included: 뉴스 퍼레이드, TV CHOSUN 뉴스9, 연애의 참견 시즌3 외 다수

**Safe (in DM):**
- 주말드라마 사랑을 처방해 드립니다.E36 → `xadk3fe`
- 시간 관찰자 더 시크릿 E1 → `xadmqw6`
- 전국네트워크뉴스 → `xadwy06`
- AI 드라마 부활수업 E2 → `xadwz9m`
- AI 드라마 부활수업 E1 → `xadx0ye`

## Credential Locations (all stale after recreation)

| File | Old Credential |
|------|---------------|
| `~/.config/rclone/rclone.conf` | `loops` / `RustFS_Loops_59074cc7c773` |
| `~/.rustfs-credentials` | `loops-app` / `fe52e40bdd93e737fe511e81daf45bbd` |
| `dm_upload_v3_fixed.py` (boto3 section) | `loops-app` / `fe52e40bdd93e737fe511e81daf45bbd` |

## Why Both Scripts Failed

| Script | Method | Failure mode |
|--------|--------|-------------|
| `dm_upload_v3.py` (orig) | `rclone` from host → `localhost:9000` | Times out — docker-proxy can't forward to container (even before recreation) |
| `dm_upload_v3_fixed.py` (fixed) | `nsenter` → boto3 inside container netns → `localhost:9000` | `InvalidAccessKeyId` — credentials changed after recreation |

## Lessons

1. Container recreation with empty volume is not detected by existing health checks (they check "is it Up?" not "is the data still there?")
2. All credential locations must be updated after container recreation
3. The S3 volume was not backed up — if the content is critical, consider rclone copy to a remote S3 or periodic backup
4. The `dm_upload_v3.py` cron script should be swapped to `dm_upload_v3_fixed.py` (or a merged version that tries nsenter first, then falls back gracefully on credential failure)
