# Da Nang Setup Reference

## Directory Structure
```
/root/danang-db/
├── danang_info.db           # SQLite database
├── youtube_uploader.py      # Upload to YT + DM with thumbnails
├── watch_and_upload.py      # Auto-detect new videos in folder → upload
├── auto_collector.py        # Web search → DB update
├── gen_html.py              # DB → static web app HTML
├── dailymotion.ini          # DM API credentials template
├── client_secret.json       # Google OAuth (user-supplied)
├── youtube_token.pickle     # Cached OAuth token
├── thumbnails/              # Auto-generated thumbnails (1280×720)
├── video_assets/
│   ├── auto_video.py        # DB → PIL frames → ffmpeg video
│   ├── create_frames.py     # Frame generator
│   ├── narration.mp3        # TTS audio
│   ├── overlays/            # Generated frame PNGs
│   └── output/              # Final MP4 videos
└── upload_log.json          # Upload history
```

## Key Commands

### Generate web app
```bash
python3 /root/danang-db/gen_html.py
```

### Upload video to YouTube
```bash
python3 /root/danang-db/youtube_uploader.py video.mp4
```

### Dual upload (YouTube + Dailymotion)
```bash
python3 /root/danang-db/youtube_uploader.py video.mp4 --to both
```

### Generate video from DB
```bash
cd /root/danang-db/video_assets
python3 auto_video.py 1       # Place ID 1
python3 auto_video.py --list-places
```

### Auto-watch for new videos
```bash
python3 /root/danang-db/watch_and_upload.py
```

### Data collection
```bash
python3 /root/danang-db/auto_collector.py
```

## Category System
```python
CATEGORIES = {
    'restaurant':  ('🍜', '#ff8c42'),   # 맛집
    'cafe':        ('☕', '#ffd166'),    # 카페  
    'tourist_spot':('🏝️', '#00c875'),   # 관광지
    'nightlife':   ('🌙', '#ff64c8'),   # 밤문화
    'massage_spa': ('💆', '#c882ff'),   # 마사지
    'convenience': ('🏪', '#64b4ff'),   # 생활편의
}
```

## Cron Jobs (active)
| Job | Schedule | Purpose |
|-----|----------|---------|
| danang-auto-collect | Mon/Thu 06:00 | Search web for new places → add to DB |
| danang-regenerate-html | Tue/Fri 08:00 | Regenerate web app from updated DB |
| danang-youtube-upload-check | Every 6h | Auto-upload videos from watch folder |
