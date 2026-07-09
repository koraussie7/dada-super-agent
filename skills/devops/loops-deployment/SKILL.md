---
name: loops-deployment
description: Deploy content (videos, posts) to a Loops/Pixelfed short-video platform running in Docker Laravel.
platforms: [linux]
---

# Loops Video Deployment

Use this skill when uploading/managing content on a Loops (Laravel-based short-video platform) instance running in Docker.

## Architecture

Loops is a Laravel Vue SPA in Docker. Key traits:
- **Vue Router** — client-side routing, NOT server-side. Video URL = `/v/{shortcode}`, NOT `/videos/{id}`.
- **Storage** — videos stored in `storage/app/public/` as flat files with short random IDs.
- **S3/MinIO** — configured but may not have write credentials. Patchable to local URL fallback.
- **API** — `GET /api/v1/video/{id}` returns video metadata. Requires OAuth passport keys.

## Deployment Workflow

### 1. Prepare the video file

```bash
docker cp /path/to/video.mp4 loops-app:/tmp/video.mp4
```

### 2. Create database record via Artisan Tinker

```bash
docker exec -w /var/www/html loops-app php artisan tinker --execute="
\$profile_id = '281620833327845378';  # danang's profile ID
\$v = new App\Models\Video();
\$v->profile_id = \$profile_id;
\$v->caption = 'Your caption here';
\$v->size_kb = intval(ceil(filesize('/tmp/video.mp4') / 1024));
\$v->is_sensitive = false;
\$v->comment_state = 4;
\$v->can_download = false;
\$v->can_duet = false;
\$v->can_stitch = false;
\$v->contains_ai = false;
\$v->contains_ad = false;
\$v->lang = 'en';
\$v->media_metadata = ['size' => ceil(filesize('/tmp/video.mp4') / 1024), 'name' => 'video.mp4', 'mime' => 'video/mp4'];
\$v->save();

// Generate short random ID
\$random = substr(str_shuffle('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'), 0, 9);

// Copy file to flat storage
\$srcPath = '/tmp/video.mp4';
\$destPath = storage_path('app/public/'.\$random.'.mp4');
copy(\$srcPath, \$destPath);

// Update record
\$v->vid = \$random;
\$v->uri = 'videos/'.\$random.'.mp4';
\$v->vid_optimized = \$random;
\$v->duration = 52;  # get from ffprobe
\$v->width = 1920;
\$v->height = 1080;
\$v->processing_status = 'processed';
\$v->status = 2;  # 2 = published
\$v->save();

// Generate thumbnail
exec('ffmpeg -i '.\$destPath.' -ss 00:00:03 -frames:v 1 '.\$destPath.'.jpg -y 2>&1', \$output, \$code);
if(\$code === 0) {
    \$v->thumbnail_path = \$random.'.jpg';
    \$v->has_thumb = true;
    \$v->save();
}

// Update profile video count
\$profile = App\Models\Profile::find(\$profile_id);
if(\$profile) { \$profile->video_count = \$profile->videos()->count(); \$profile->save(); }
" 2>&1
```

### 3. Fix Common Infrastructure Issues

#### Issue: API returns 500 "Invalid key supplied"
**Fix:** Generate OAuth passport keys
```bash
docker exec -w /var/www/html loops-app php artisan passport:keys --force
```

#### Issue: Video src_url points to S3/MinIO but file only in local storage
**Fix:** Patch `app/Services/VideoService.php` inside container:
```php
// Replace line with Storage::disk('s3')->url(...) with:
if (\$video->is_local) {
    \$mediaUrl = url('/storage/' . \$video->vid_optimized . '.mp4');
} else {
    \$mediaUrl = Storage::disk('s3')->url(\$video->vid_optimized);
}
```
Apply via: `docker exec loops-app sed -i '91s/.*/LINE/' /var/www/html/app/Services/VideoService.php`
Or replace the entire method with a clean version.

#### Issue: 404 page on /videos/{id}
**Cause:** Vue router only has route `/v/:id` (shortcode), not `/videos/{numeric_id}`.
**Fix:** Use correct URL: `https://loops.privseai.com/v/{shortcode}` where shortcode = `$video->hashid()`.

### 4. Verify Deployment

```bash
# API check
curl -s "https://loops.privseai.com/api/v1/video/{ID}" -H "Accept: application/json"

# Direct file access
curl -s -o /dev/null -w "%{http_code}" "https://loops.privseai.com/storage/{short_id}.mp4"

# Browser test (via Puppeteer)
# Load page, check for <video> element with readyState=4
```

## Key URLs

- Video page: `https://loops.privseai.com/v/{shortcode}`
- API: `GET /api/v1/video/{db_id}`
- Direct file: `https://loops.privseai.com/storage/{vid}.mp4`
- Profile: `https://loops.privseai.com/{username}`
- Short URL: `https://loops.privseai.com/v/{shortcode}` (same as page)

## Environment Notes

- Container name: `loops-app`
- App directory: `/var/www/html`
- Storage: `/var/www/html/storage/app/public/` (mounted from host `./storage/`)
- Profile IDs are user-specific. Check with: `User::find({id})->profile_id`
- Docker compose is at `/root/loops-main/docker-compose.yml`
- Only `./storage` and `./bootstrap/cache` are volume-mounted; app code is baked into image
