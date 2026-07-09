---
name: loops-video-platform
description: Administer a Loops (Pixelfed fork) short-video platform — Docker-based Laravel app with MinIO S3, video uploads, DB fixes, and troubleshooting
platforms: [linux]
tags: [loops, pixelfed, video, laravel, docker, minio]
---

# Loops Video Platform Administration

## Overview

Loops is a short-form video platform (Pixelfed fork) built on Laravel, running in Docker. Typical stack: nginx → PHP-FPM, MySQL, Redis, MinIO (S3-compatible storage). This skill covers administration, video management, and common fixes.

## Architecture

Loops is a Laravel Vue SPA running in Docker. Key architectural traits:

- **Vue Router** — client-side routing, NOT server-side. Video URLs use `/v/{shortcode}` (short random ID), not `/videos/{numeric_id}`.
- **Storage** — videos stored as flat files in `storage/app/public/` with short random 9-character filenames. The `vid` field holds just the basename (no extension, no path).
- **S3/MinIO** — configured but may not have write credentials for local-admin workflows. Videos with `is_local = 1` need VideoService patched to serve from local storage instead of S3 URLs.
- **API** — `GET /api/v1/video/{id}` returns video metadata. Requires OAuth passport keys generated via `php artisan passport:keys`.
- **Code baked into image** — Only `./storage` and `./bootstrap/cache` are volume-mounted; the app code (`app/Services/`, etc.) is baked into the Docker image and must be edited inside the container with `docker exec`.

## Key URLs

| URL | Purpose |
|-----|---------|
| `https://{domain}/v/{shortcode}` | Video page (Vue SPA route) |
| `https://{domain}/api/v1/video/{db_id}` | Video metadata API |
| `https://{domain}/storage/{vid}.mp4` | Direct video file access |
| `https://{domain}/{username}` | User profile page |

## Key Paths

| Item | Path |
|------|------|
| App root (host) | `/root/loops-main/` |
| Docker compose | `/root/loops-main/docker-compose.yml` |
| App container | `loops-app` |
| Horizon queue | `loops-horizon` |
| Storage (mounted) | `./storage:/var/www/html/storage` |
| .env | `/root/loops-main/.env` |

## Video Upload (via tinker)

Use when normal web upload fails or for bulk/programmatic uploads.

### 1. Create Video Record

```bash
docker exec -w /var/www/html loops-app php artisan tinker
```

```php
$model = new App\Models\Video();
$model->profile_id = '{profile_id}';           // from User model
$model->caption = 'Your caption #hashtag';
$model->size_kb = ceil(filesize($videoPath) / 1024);
$model->is_sensitive = true;                   // or false
$model->comment_state = 4;                     // 4 = enabled
$model->can_download = false;
$model->can_embed = false;
$model->can_duet = false;
$model->can_stitch = false;
$model->contains_ai = false;
$model->contains_ad = false;
$model->lang = 'en';
$model->media_metadata = [
    'size' => ceil(filesize($videoPath) / 1024),
    'name' => 'video.mp4',
    'mime' => 'video/mp4',
];
$model->save();
```

### 2. Copy Video to Storage

```php
// Generate short random ID (9 chars)
$random = substr(str_shuffle('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'), 0, 9);

// Copy file to flat storage
$destPath = storage_path('app/public/' . $random . '.mp4');
copy($videoPath, $destPath);

// Update video record
$model->vid = $random;
$model->uri = 'videos/' . $random . '.mp4';
$model->vid_optimized = $random;       // CRITICAL: must match vid
$model->duration = {seconds};
$model->width = 1920;
$model->height = 1080;
$model->processing_status = 'processed';
$model->has_processed = true;
$model->status = 2;                    // 2 = published
$model->save();
```

### 3. Generate and Set Thumbnail

```bash
docker exec loops-app ffmpeg -i /path/to/video.mp4 -ss 00:00:03 -frames:v 1 \
  -vf "scale=640:360" /tmp/thumbnail.jpg -y
```

```php
$thumbDest = storage_path('app/public/' . $random . '.jpg');
copy('/tmp/thumbnail.jpg', $thumbDest);

$model->thumbnail_path = $random . '.jpg';
$model->has_thumb = true;
$model->save();
```

### 4. Update Profile Count & Sync Hashtags

```php
$profile = App\\Models\\Profile::find($profile_id);
$profile->video_count = $profile->videos()->count();
$profile->save();

$model->syncHashtagsFromCaption();
```

### Programmatic Upload (via PHP Script)

For automation scripts and bulk uploads where interactive `tinker` is impractical,
deploy a standalone PHP script inside the container and call it from shell scripts.

**Deploy:**
```bash
docker cp templates/programmatic-upload.php loops-app:/var/www/html/artisan_loop_upload.php
```

**Use from any shell script or cron:**
```bash
# Copy video into container storage
docker cp /path/to/video.mp4 \
  loops-app:/var/www/html/storage/app/public/videos/video123.mp4

# Create database record (returns "OK:{video_id}")
docker exec loops-app php /var/www/html/artisan_loop_upload.php \
  video123.mp4 "Caption text #tags"
```

**Minimal field set** that works for this uploader:
- `profile_id`, `vid`, `caption`, `status=2`, `visibility=1`
- `is_local=1`, `is_adult=1`, `has_audio=1`

This is significantly simpler than the full tinker-based creation — `vid` can be
the full filename (e.g. `video123.mp4`) rather than a short random ID.

### Alternative: vid as full filename

The `vid` field does NOT have to be a short random 9-char string. It can hold the
full source filename (e.g. `gana-3391-uncensored-leak_short.mp4`). The
`vid_optimized` field can similarly hold the full filename. This is useful for
programmatic/import workflows where you want to track origin.

## External Video Import (yt-dlp + FFmpeg)

Import videos from external sites (xhamster, missav, xvideos, etc.) and upload as 9:16 vertical shorts.

### Full Pipeline

```bash
# 1. Download
yt-dlp -o "source_%(id)s.%(ext)s" "https://external-site.com/video/123"

# 2. 9:16 vertical crop + 180s truncation
INPUT=$(ls -t source_*.mp4 2>/dev/null | head -1)
ffmpeg -y -i "$INPUT" -t 180 \
  -vf "scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2" \
  -c:v libx264 -preset fast -crf 23 \
  -c:a aac -b:a 128k -movflags +faststart output_short.mp4

# 3. Thumbnail (frame at 3s)
ffmpeg -y -i output_short.mp4 -ss 00:00:03 -frames:v 1 \
  -vf "scale=640:360" output_thumb.jpg

# 4. Copy into Loops container
docker cp output_short.mp4 loops-app:/var/www/html/storage/app/public/videos/
docker cp output_thumb.jpg loops-app:/var/www/html/storage/app/public/

# 5. Create DB record (tinker)
docker exec -w /var/www/html loops-app php artisan tinker --execute="
\$v = new App\\Models\\Video();
\$v->profile_id = 1;
\$v->caption = 'Your caption #shorts';
\$v->vid = 'output_short';
\$v->vid_optimized = 'output_short.mp4';
\$v->thumbnail_path = 'output_thumb.jpg';
\$v->has_thumb = true;
\$v->is_local = 1;
\$v->is_adult = 1;       // or false for SFW
\$v->has_audio = 1;
\$v->status = 2;         // 2 = published
\$v->visibility = 1;
\$v->save();
echo 'OK:'.\$v->id;
"
```

### Common Source Sites

| Site | Tool | Notes |
|------|------|-------|
| xhamster.desi | yt-dlp | May need --cookies or user-agent override |
| missav.ws / missav | custom (curl_cffi) | HLS segments, not direct MP4 — use the dm265 pipeline script |
| xvideos.com | yt-dlp | Usually works directly |
| spankbang.com | yt-dlp | May need --referer |
| Generic HLS | curl_cffi + ffmpeg concat | See `scripts/hls-download.py` if available |

### FFmpeg Vertical Crop Patterns

| Effect | Command |
|--------|---------|
| **Crop center** (best for portrait content) | `crop=ih*9/16:ih` then `scale=720:1280` |
| **Pad black bars** (safe for any aspect) | `scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2` |
| **Smart crop** (if main subject centered) | `crop=min(iw\\,ih*9/16):min(ih\\,iw*16/9)` then scale |

Start with the **pad** pattern — it never cuts off content. Switch to **crop** if the black bars are undesirable and the subject is frame-centered.

### Required Tools

```bash
# Ensure these are installed
which yt-dlp || (apt update && apt install -y yt-dlp)
which ffmpeg || (apt update && apt install -y ffmpeg)
```

### Pitfalls

- **`yt-dlp` blocked by Cloudflare** — Add `--user-agent "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"` or `--add-header "Referer:https://..."`.
- **HLS sites (missav/dm265)** — Don't produce direct MP4s. Need segment-by-segment download with curl_cffi (impersonate Chrome) and ffmpeg concat. See `scripts/dm265-shorts-generator.py` for the full pipeline.
- **Adult content flag** — Always set `is_adult = 1` when importing from adult sites. Loops' explore page may filter based on this.
- **Local storage requirement** — External imports won't be on S3. Ensure `is_local = 1` is set and `VideoService` is patched to serve local URLs.
- **Profile_id** — Check which user owns the upload: `docker exec loops-app php artisan tinker --execute="echo App\\Models\\Profile::first()->id;"`. The cron/dm265 uploads use profile_id 1.

## Broken Thumbnails / Image Corruption

When individual video pages show broken thumbnail images (이미지 깨짐), usually on the video detail page but not necessarily the thumbnails on the explore/feed page.

### Quick Diagnosis

**Pre-check**: Verify the project exists at the expected path. If `test -d /root/loops-main` fails, search with `find / -maxdepth 4 -name artisan -type f 2>/dev/null` to locate the Loops installation — the directory may be named differently (e.g., `loops`, `loops-app`).

```bash
# 1. Check storage symlink (most common cause)
ls -la /root/loops-main/public/storage
# Should point to: ../../storage/app/public
# If missing or wrong, recreate inside the container:
docker exec -w /var/www/html loops-app php artisan storage:link

# 2. Check actual thumbnail files
docker exec loops-app ls -la /var/www/html/storage/app/public/
# Thumbnails should be .jpg files alongside .mp4 files
# If empty or missing, files were never generated

# 3. Try serving a thumbnail directly
curl -sI "https://loops.privseai.com/storage/{vid}.jpg" | head -5
# Expected: HTTP/1.1 200 OK, Content-Type: image/jpeg
# If 404: symlink or file missing
# If 403: permissions

# 4. Check FFmpeg (used for thumbnail generation) inside the container
docker exec loops-app which ffmpeg && docker exec loops-app ffmpeg -version 2>&1 | head -3
# If not found inside container:
docker exec loops-app apt update && docker exec loops-app apt install -y ffmpeg
```

### Root Causes & Fixes

| Symptom | Cause | Fix |
|---------|-------|-----|
| `public/storage` → 404 | Symlink broken | `php artisan storage:link` inside container |
| Thumbnail files missing | FFmpeg not installed or failed during upload | Reinstall FFmpeg, regenerate thumbnails |
| Thumbnail files exist (0-byte) | Storage permission error during generation | `chmod -R 775 storage/app/public` |
| Images load but corrupted | Partial write or disk full | Regenerate specific thumbnails |
| Some videos OK, some broken | Only new uploads affected (FFmpeg regression) | Check `docker exec loops-app ffmpeg -version` |
| All video thumbnails show same image | Thumbnail generation cached wrong frame | Check `thumbnail_path` DB field points to correct file |

### Regenerate Single Thumbnail

```bash
docker exec loops-app bash -c "
  vid=\$(docker exec loops-app php -r \"echo App\\\\Models\\\\Video::find('{ID}')->vid;\")
  ffmpeg -i /var/www/html/storage/app/public/\$vid.mp4 \
    -ss 00:00:03 -frames:v 1 -vf 'scale=640:360' \
    /var/www/html/storage/app/public/\$vid.jpg -y
"
```

### Bulk Thumbnail Regeneration (All Videos Missing Thumbnails)

```bash
docker exec -w /var/www/html loops-app php artisan tinker --execute="
\$videos = App\\Models\\Video::whereNull('thumbnail_path')->orWhere('has_thumb', false)->get();
echo 'Missing thumbnails: '.\$videos->count().PHP_EOL;
foreach (\$videos as \$v) {
  if (\$v->vid) {
    \$mp4 = storage_path('app/public/'.\$v->vid.'.mp4');
    \$jpg = storage_path('app/public/'.\$v->vid.'.jpg');
    if (file_exists(\$mp4)) {
      exec(\"ffmpeg -i \$mp4 -ss 00:00:03 -frames:v 1 -vf 'scale=640:360' \$jpg -y 2>/dev/null\", \$out, \$rc);
      if (\$rc === 0) {
        \$v->thumbnail_path = \$v->vid.'.jpg';
        \$v->has_thumb = true;
        \$v->save();
        echo 'OK: '.\$v->id.PHP_EOL;
      } else {
        echo 'FAIL: '.\$v->id.' - ffmpeg error'.PHP_EOL;
      }
    }
  }
}
"
```

### Verify Thumbnail Served Correctly

```bash
# Check HTTP headers for a specific thumbnail
curl -sI "https://loops.privseai.com/storage/{vid}.jpg"
# Check: Content-Type: image/jpeg, Content-Length > 1000

# Compare with video file
curl -sI "https://loops.privseai.com/storage/{vid}.mp4"
```

### Prevention

Add to post-upload validation: after creating a video record, verify that the thumbnail file exists and is non-zero:

```bash
# In upload script, after generating thumbnail:
[ -s "/path/to/thumbnail.jpg" ] && echo "Thumbnail OK" || echo "Thumbnail MISSING"
```

Also add to the auto-heal rotation: weekly check for videos where `has_thumb = false` or `thumbnail_path IS NULL`.

## Common Fixes

### "Invalid key supplied" — API returns 500

OAuth/Passport keys are missing. Generate them:

```bash
docker exec -w /var/www/html loops-app php artisan passport:keys --force
```

### Video API returns 500 / "Server Error"

Most likely `vid_optimized` or `thumbnail_path` is null. The VideoService tries `Storage::disk('s3')->url(null)` which throws `TypeError: PathPrefixer::prefixPath(): Argument #1 ($path) must be of type string, null given`.

**Fix**: Set `vid_optimized = <vid>` and `thumbnail_path`.

Alternatively, the S3 disk config may be broken. Check with:

```bash
docker exec -w /var/www/html loops-app php artisan tinker --execute="
config('filesystems.disks.s3');
"
```

### Local videos failing (S3 URL inaccessible)

If videos are stored locally (`is_local = 1`) but the API returns S3 URLs, the `VideoService::getMediaData()` method at `app/Services/VideoService.php` line 91+ needs patching.

**Fix**: Replace the S3-only URL construction with a conditional:

```php
if ($video->is_local) {
    $mediaUrl = url('/storage/' . $video->vid_optimized . '.mp4');
    $thumb = url('/storage/' . $video->thumbnail_path);
} else {
    $mediaUrl = Storage::disk('s3')->url($video->vid_optimized);
    $thumb = Storage::disk('s3')->url($video->thumbnail_path);
}
```

Apply the fix inside the container (since code is baked into the Docker image, not volume-mounted):

```bash
docker exec loops-app sed -i '91s/.*/    ... /' /var/www/html/app/Services/VideoService.php
```

Or write the whole file via heredoc + cp.

### Video page loads but shows 404 / blank

The Vue SPA returns HTTP 200 but client-side routing shows a 404. Check:
1. API returns valid JSON: `curl -s "https://{domain}/api/v1/video/{id}" -H "Accept: application/json"`
2. Passport keys exist (see above)
3. `is_sensitive` — if `true`, users need "show sensitive content" enabled
4. `vid_optimized` is set (see above)

### Storage format

Loops stores videos as flat files in `storage/app/public/` with short random filenames (9 chars, no extension in DB). The `vid` field is just the base name, and `.mp4` is added when constructing URLs.

```
storage/app/public/
├── AbCdEf123.mp4     ← video file
├── AbCdEf123.jpg     ← thumbnail
├── XyZ789Ab.mp4
└── XyZ789Ab.jpg
```

## Database Access

```bash
# Direct mysql
docker exec -it loops-db mysql -u loops_admin -p

# Via tinker
docker exec -w /var/www/html loops-app php artisan tinker
```

## Useful Commands

### Debugging Checklist

See `references/debugging.md` for a structured step-by-step debugging flow: check DB record → check API → check media URLs → check page in browser, with common error quick-fixes.

### Worker Monitoring Dashboard

See `references/loop-master-worker-monitoring.md` for the full monitoring reference: status JSON schema, fetch architecture, key metrics, failure modes, and delta-analysis pattern used by the cron-based dashboard pipeline.

```bash
# Clear all caches
docker exec -w /var/www/html loops-app php artisan cache:clear
docker exec -w /var/www/html loops-app php artisan config:clear

# Clear video media cache
docker exec -w /var/www/html loops-app php artisan tinker --execute="
App\Services\VideoService::getMediaData('{video_id}', true);
"

# List routes
docker exec -w /var/www/html loops-app php artisan route:list --path=video

# Check video record
docker exec -w /var/www/html loops-app php artisan tinker --execute="
\$v = App\Models\Video::find('{id}');
echo 'vid: '.\$v->vid.' optimized: '.\$v->vid_optimized.' thumb_path: '.\$v->thumbnail_path.PHP_EOL;
"

# Restart containers
cd /root/loops-main && docker compose restart
```

## Pitfalls

- **`vid_optimized` must be set** — The VideoService uses it to build `src_url`. If null, the API crashes with a TypeError.
- **`thumbnail_path` format** — Must be just the filename for local storage (e.g. `AbCdEf123.jpg`), not a full path.
- **Code changes need container writes** — The app code is in the Docker image, not mounted from host (except storage/). Edit files inside the container with `docker exec`.
- **MinIO credentials** — `loops-app` user may have read-only access. For S3 writes, check MinIO admin credentials.
- **is_sensitive** — If true, video is hidden behind content warning. Set to `false` for public access without login.
- **OAuth keys** — Fresh installs or volume wipes may lose passport keys. Generate with `php artisan passport:keys`.
