# USADISK Drama Pipeline — Inline HLS

Created June 2026 as a drama-focused alternative to the general 5-category v3 pipeline.

## Location

`/root/usadisk_drama_download.py`

## Key Difference from v3

| Aspect | v3 Pipeline | Drama Pipeline |
|--------|-------------|----------------|
| Scope | 5 categories (드라마/예능/뉴스/시사교양/웹드라마) | **Drama only** (tvN/KBS Joy/XtvN/웹드라마 + 드라마 keyword) |
| HLS timing | Separate hls_worker (MP4 → S3 → later transcode) | **Inline HLS** — transcode during download, before S3 upload |
| Max per run | 3-5 per category (up to 16) | 3 max (drama focus) |
| State file | `~/ott-project/data/pipeline225_state.json` | `~/ott-project/data/drama_state.json` |
| Serving copy | Background via `copy_to_local_video_dir()` | **Explicit** — copies HLS dir to `/data/universe-videos/hls/` |
| DM upload | Integrated (multipart) | Not integrated (pure HLS pipeline) |

## Flow

```
GraphQL search (드라마 keyword + channels 14/16/17/18)
  → 720p file filter
  → Get download URL (PurchaseItem mutation)
  → Download MP4 to ~/usadisk_downloads/
  → FFmpeg HLS transcode (in same temp dir)
  → Upload HLS dir to S3 (rustfs:usadisk-videos/hls/{name}/)
  → Upload MP4 to S3 (for DM backup)
  → Copy HLS to /data/universe-videos/hls/ (Caddy serving)
  → Delete local MP4 + HLS temp
  → Update state
```

## HLS Transcode Command (patched 2026-06-06 — stream copy)

**⚠️ PATCHED:** Original used `-c:v libx264` (software re-encode). Since the MP4 is already H.264 720p, this was extremely slow (~0.3× realtime). Changed to `-c copy` which runs at ~10× realtime.

```python
cmd = [
    "ffmpeg", "-y",
    "-i", str(mp4_path),
    "-c", "copy",
    "-start_number", "0",
    "-hls_time", "10",
    "-hls_playlist_type", "vod",
    "-hls_segment_filename", str(hls_out / "seg-%03d.ts"),
    "-hls_list_size", "0",
    "-max_muxing_queue_size", "1024",
    str(playlist),
]
```

## Why Inline HLS (Lesson Learned)

**Question from production:** "크론잡에서 비디오다운로드할때 hls 작업을 진행 아니면 업로드할때?"

**Answer:** Download time. The MP4 is already on disk from the download — transcode before uploading to S3. This avoids:
- A second read pass by a separate hls_worker daemon (I/O waste)
- A separate S3→local download just for HLS (bandwidth waste)
- Polling/state tracking for an async worker

**Downside:** Pipeline takes longer (transcode time = ~1-3× video duration), but the disk I/O savings and architectural simplicity make it worth it.

## Targeted Drama Channels

```python
DRAMA_CHANNELS = {
    "14": "tvN",
    "16": "KBS Joy",
    "17": "XtvN",
    "18": "웹드라마",
}
```

Plus any episode matching "드라마" keyword search from any channel.

**⚠️ Known channel coverage gaps:** Channels 89 and 45 host content labeled "웹드라마" in their titles but are NOT in DRAMA_CHANNELS or CHANNEL_NAMES — episodes on those channels are silently skipped. The keyword search also only uses "드라마" (not "웹드라마"). See `references/drama-channel-coverage-gaps.md` for full analysis and fix recommendations.

## First Run Results (2026-06-06)

- Authentication: ✅ JWT token loaded
- Search: Found 2 drama candidates with 720p in last 48h
- One candidate: [tvN] 구기동 프렌즈 Ep.9 (2GB)
- Download speed: cold start ~0.2MB/s → ramps to ~11MB/s over 60s
- 2GB file: ~3 min download + ~3 min transcode = ~6 min total per file

## Run Results (2026-06-08)

### Episode Processed
- **[EBS] AI 드라마 - 부활수업 — Ep.10** (백범 김구 - 우리 시대의 사랑)
- 720p file ID: 52655101
- Episode ID: `EBS.AI드라마-부활수업-백범김구-우리시대의사랑-10`
- Source: Found via "드라마" keyword search (EBS channel 5, not in DRAMA_CHANNELS)

### Performance
- **Download**: 192 MB at avg 4.8 MB/s (cold start) — took ~40s
- **HLS**: 59 segments, stream copy (`-c copy`), completed in ~1s
- **Throughput**: Whole download+transcode cycle ~41s for 192MB file

### S3 Upload — Blocked
- **Failure**: `rclone copy` to `rustfs:usadisk-videos/hls/AI_드라마_-_부활수업_E10/` failed with DNS resolution error
- **Root cause**: rclone config endpoint `http://rustfs-container:9000` — hostname unresolvable from host
- **Docker compose service name** (in `/opt/Jellyfish/deploy/compose/docker-compose.yml`): `rustfs` (not `rustfs-container`)
- **Docker daemon state**: `docker info` works, but `docker ps` / `docker compose ps` time out — networking stack broken
- **Correct endpoint** (per skill docs): `http://127.0.0.1:9000`

### Manual Fallback
1. Copied HLS to serving dir: `cp -r ~/usadisk_downloads/hls/AI_드라마_-_부활수업_E10 /data/universe-videos/hls/`
2. Updated state file (`~/ott-project/data/drama_state.json`) manually with status `completed (no S3 - rustfs-container unreachable)`
3. Cleaned local temp: `rm -rf ~/usadisk_downloads/*`
4. Total state: 5 entries (4 prior + 1 new)
5. 36 GB free on / (85% used)

### Key Discovery — Rclone Endpoint Drift
The `~/.config/rclone/rclone.conf` for remote `rustfs` uses `http://rustfs-container:9000` but the skill documents `http://127.0.0.1:9000`. The container hostname resolves neither from Docker DNS (if container is down) nor from `/etc/hosts`. The Docker compose file at `/opt/Jellyfish/deploy/compose/` calls the service `rustfs`, not `rustfs-container`. This config drift will block ALL S3 uploads until fixed or Docker networking is restored.

## Future Improvements

- Add DM upload after HLS (currently not integrated — file exists in S3 for DM cron to pick up)
- Merge into main v3 pipeline as a drama-first mode (skip other categories if drama candidates exist)
- Add rate limiting: only process 1 file at a time (FFmpeg is CPU-heavy)
