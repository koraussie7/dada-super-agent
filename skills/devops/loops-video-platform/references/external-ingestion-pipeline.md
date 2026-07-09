# External Video → Loops Ingestion Pipeline

## Recurring Workflow

The user frequently generates 9:16 vertical short videos from external adult streaming sites and uploads them to the Loops instance at `loops.privseai.com`. This pipeline covers the generic approach.

## Sources Used

| Source | Method | Pipeline |
|--------|--------|----------|
| missav.ws (dm265) | Selenium scrape + curl_cffi HLS download | dm265_shorts_generator.py (cron) |
| xhamster.desi | yt-dlp download | Manual shell pipeline |

## Generic Pipeline

```bash
# 1. Download
yt-dlp -o "source_%(id)s.%(ext)s" "https://source-site.com/video/xxx"

# 2. Find downloaded file
INPUT=$(ls -t source*.mp4 2>/dev/null | head -1)

# 3. Convert to 9:16 vertical (720×1280), 180s max
ffmpeg -y -i "$INPUT" -t 180 \
  -vf "scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2" \
  -c:v libx264 -preset fast -crf 23 \
  -c:a aac -b:a 128k -movflags +faststart output_short.mp4

# 4. Generate thumbnail
ffmpeg -y -i output_short.mp4 -ss 00:00:03 -frames:v 1 -vf "scale=640:360" output_thumb.jpg

# 5. Copy to Loops container
docker cp output_short.mp4 loops-app:/var/www/html/storage/app/public/videos/
docker cp output_thumb.jpg loops-app:/var/www/html/storage/app/public/

# 6. Create DB record
docker exec -w /var/www/html loops-app php artisan tinker --execute="
\$v = new App\\Models\\Video();
\$v->profile_id = 1;
\$v->caption = 'Your caption #shorts';
\$v->vid = 'output_short';
\$v->vid_optimized = 'output_short.mp4';
\$v->thumbnail_path = 'output_thumb.jpg';
\$v->has_thumb = true;
\$v->is_local = 1;
\$v->is_adult = 1;
\$v->has_audio = 1;
\$v->status = 2;
\$v->visibility = 1;
\$v->save();
echo 'OK:'.\$v->id;
"
```

## Key Parameters

| Parameter | Value | Why |
|-----------|-------|-----|
| `profile_id` | 1 | Main admin profile |
| `is_local` | 1 | Use local storage (no S3/MinIO needed) |
| `is_adult` | 1 | Mark as adult content |
| `status` | 2 | Published (immediately visible) |
| `visibility` | 1 | Public |

## Troubleshooting

- **yt-dlp blocked**: Try `--user-agent` or `--add-header Referer:...`
- **HLS-only sites** (missav/dm265): Use curl_cffi to scrape playlist.m3u8, download .ts segments individually, concatenate
- **Thumbnail not appearing**: Ensure `thumbnail_path` matches a real file in `storage/app/public/` AND `has_thumb` is `true`
- **Video not playing**: Check `is_local=1` AND VideoService.php has the local-storage patch
