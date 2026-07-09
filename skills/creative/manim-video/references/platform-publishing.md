# Platform Publishing

> How to publish Manim-generated videos to social video platforms (Loops, TikTok, YouTube Shorts, etc.)

## Overview

The Manim pipeline produces landscape-orientation videos (typically 1920×1080). Before publishing to short-form video platforms, you usually need to:

1. **Crop/resize to 9:16 vertical** (1080×1920) — required by TikTok, YouTube Shorts, Instagram Reels, and Loops
2. **Trim and speed-ramp** for platform-specific duration limits
3. **Upload** via API or direct server manipulation

---

## Step 1: Convert Landscape → Vertical Shorts

### Basic conversion: crop center + dark padding

```bash
ffmpeg -y -i final.mp4 \
  -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#0a0a1a" \
  -c:v libx264 -preset fast -crf 23 \
  -c:a aac -b:a 128k \
  shorts.mp4
```

- `scale=1080:1920:force_original_aspect_ratio=decrease` — scales to fit within 1080×1920
- `pad=1080:1920` — fills remaining space with background color
- `color=#0a0a1a` — dark background (match typical Manim background)

### Speed ​​up for shorter runtime

```bash
ffmpeg -y -i final.mp4 \
  -filter:v "setpts=0.5*PTS,scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#0a0a1a" \
  -filter:a "atempo=2.0" \
  -c:v libx264 -preset fast -crf 23 \
  -c:a aac -b:a 128k \
  -t 26 \
  shorts.mp4
```

- `setpts=0.5*PTS` — speeds video to 2× (0.33 = 3×, 0.25 = 4×)
- `atempo=2.0` — speeds audio to match (max 2.0; chain multiple for higher: `atempo=2.0,atempo=1.5` for 3×)
- `-t 26` — trim to 26 seconds

### Extract only key scenes (concatenation approach)

For a ranking/countdown video, extract each rank as a separate segment, speed it up, then concat:

```bash
# Extract intro (normal speed)
ffmpeg -y -i final.mp4 -ss 0 -t 2.5 \
  -filter:v "setpts=1.0*PTS" -filter:a "atempo=1.0" \
  -c:v libx264 -preset fast 01_intro.mp4

# Extract rank segments (2.5× speed)
ffmpeg -y -i final.mp4 -ss 2.5 -t 3 \
  -filter:v "setpts=0.4*PTS" -filter:a "atempo=2.5" \
  -c:v libx264 -preset fast 02_rank.mp4

# Concat all segments
printf "file '%s'\n" 01_intro.mp4 02_rank.mp4 > concat.txt
ffmpeg -y -f concat -safe 0 -i concat.txt -c copy concat_raw.mp4

# Then convert to vertical
ffmpeg -y -i concat_raw.mp4 \
  -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#0a0a1a" \
  -c:v libx264 -preset fast -crf 23 -c:a aac -b:a 128k \
  shorts.mp4
```

---

## Step 2: Platform-Specific Guidelines

| Platform | Max Duration | Format | Notes |
|----------|-------------|--------|-------|
| TikTok | 3 min (60s recommended) | 9:16 vertical | Loops on autoplay |
| YouTube Shorts | 60s | 9:16 vertical | Under 60s = Shorts badge |
| Instagram Reels | 90s | 9:16 vertical | Loops on autoplay |
| **Loops** (FOSS) | 180s configurable | 9:16 or 16:9 | See below |

---

## Step 3: Upload to Loops (Laravel + Vue SPA)

### Architecture notes

Loops stores:
- **Videos** in `storage/app/public/` as flat files with short random IDs (e.g. `9Zp3Hd8iI.mp4`)
- **Thumbnails** as same-name `.jpg` files alongside
- **Database records** in `videos` table with `vid` = short ID (no extension), `vid_optimized` = same as `vid`, `uri` = `videos/{vid}.mp4`
- **S3/MinIO** optional; the app falls back to local storage via `is_local=1`

### Upload without API (direct server access)

```bash
# 1. Copy video & thumbnail to container
docker cp shorts.mp4 loops-app:/tmp/
docker cp thumb.jpg loops-app:/tmp/

# 2. Generate random short ID
RANDOM_ID=$(tr -dc 'a-zA-Z0-9' < /dev/urandom | fold -w 9 | head -1)

# 3. Move files to storage
docker exec loops-app bash -c "cp /tmp/shorts.mp4 /var/www/html/storage/app/public/${RANDOM_ID}.mp4"
docker exec loops-app bash -c "cp /tmp/thumb.jpg /var/www/html/storage/app/public/${RANDOM_ID}.jpg"

# 4. Create DB record via tinker
docker exec -w /var/www/html loops-app php artisan tinker --execute="
\$v = new App\Models\Video();
\$v->profile_id = 'PROFILE_ID';  # from \App\Models\User::find(N)->profile_id
\$v->caption = 'Your caption with #hashtags';
\$v->vid = '${RANDOM_ID}';
\$v->vid_optimized = '${RANDOM_ID}';
\$v->uri = 'videos/${RANDOM_ID}.mp4';
\$v->thumbnail_path = '${RANDOM_ID}.jpg';
\$v->has_thumb = true;
\$v->is_local = true;
\$v->is_sensitive = false;
\$v->status = 2;  # published
\$v->duration = 26;  # seconds
\$v->width = 1080;
\$v->height = 1920;
\$v->size_kb = 1234;  # file size in KB
\$v->processing_status = 'processed';
\$v->has_processed = true;
\$v->comment_state = 4;
\$v->can_download = false;
\$v->can_embed = false;
\$v->media_metadata = ['size' => 1234, 'name' => 'shorts.mp4', 'mime' => 'video/mp4'];
\$v->save();
echo \$v->id;
"
```

### Fixing "Server Error" / video API 500

Common issues and fixes:

| Symptom | Cause | Fix |
|---------|-------|-----|
| API returns 500, log shows `PathPrefixer::prefixPath() null` | `vid_optimized` is null | Set `\$v->vid_optimized = \$v->vid` |
| `Invalid key supplied` from CryptKey.php | Missing OAuth keys | `docker exec loops-app php artisan passport:keys --force` |
| Video URL points to S3/IP but file is local | VideoService always uses S3 URL | **Patch**: In `app/Services/VideoService.php`, replace `\$mediaUrl = Storage::disk('s3')->url(...)` with local URL fallback when `\$video->is_local` |
| 404 page on `/videos/{id}` | Wrong URL format | **Use `/v/{shortcode}`** where `shortcode` = `\$v->hashid()`. Find it via `curl` to the API: `GET /api/v1/video/{id}` |
| User sees 404 in SPA | Vue router has no `/videos/:id` route | Frontend route is `/v/:id` (shortcode), not `/videos/:database_id` |

### Correct URL format

The Loops frontend uses `/v/{shortcode}` (not `/videos/{database_id}`):

```bash
# Get shortcode from hashid
SHORTCODE=$(docker exec -w /var/www/html loops-app php artisan tinker --execute="
echo App\Models\Video::find('VIDEO_ID')->hashid();
")
echo "https://loops.privseai.com/v/${SHORTCODE}"
```

### Configuration fixes

```bash
# Generate OAuth keys (fixes 'Invalid key supplied')
docker exec -w /var/www/html loops-app php artisan passport:keys --force

# Clear caches
docker exec -w /var/www/html loops-app php artisan cache:clear
docker exec -w /var/www/html loops-app php artisan config:clear
```

---

## Pitfalls

- **`vid_optimized` must be set** — if null, the VideoResource crashes with a PathPrefixer exception. Always set it to the same value as `vid` for local files.
- **Storage link** — `storage:link` must exist in the container for local storage URLs to resolve. The Loops Dockerfile auto-runs this via `AUTORUN_LARAVEL_STORAGE_LINK=true`.
- **OAuth keys** — Missing `storage/oauth-*.key` files cause `Invalid key supplied` errors across the API. Run `passport:keys` once after initial setup.
- **VideoService S3 assumption** — The stock `VideoService.php` always calls `Storage::disk('s3')->url()`, which fails for local-only files. Patch line 91 to check `$video->is_local` first.
- **Duration must be an integer** — The `duration` column casts to `integer`. Passing a float (e.g., 25.7) will silently truncate.
