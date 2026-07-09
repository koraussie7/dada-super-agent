# Loops Direct Video Upload (Without SPA Frontend)

Upload a video to the user's Loops instance (`loops.privseai.com`) by creating database records directly, bypassing the Vue.js SPA upload form. Useful when API session auth is complex or the upload endpoint doesn't respond.

## Architecture

Loops is a Laravel + Vue.js SPA running in Docker. The SPA handles uploads via `POST /api/v1/studio/upload` which requires a session cookie. When that's impractical, create the `Video` model directly in the database and place files in the right storage path.

**Critical storage format**: Videos are stored as flat files directly in `storage/app/public/{random_id}.mp4` — NOT in nested subdirectories. The `vid` field is just the short random string (e.g., `9Zp3Hd8iI`), and `uri` is `videos/{random_id}.mp4`. This matches how Loops' Video model and API resource expect to find the file.

## Steps

### 1. Find the User's Profile ID

```bash
docker exec loops-app php artisan tinker --execute="
\$users = \App\Models\User::where('username', 'danang')->get(['id','username','email','profile_id']);
foreach(\$users as \$u) {
    echo 'User: '.\$u->username.' | Profile ID: '.\$u->profile_id.PHP_EOL;
}
"
```

### 2. Copy Video File into the Container

```bash
docker cp /path/to/video.mp4 loops-app:/tmp/video.mp4
```

### 3. Generate a Short Random ID for Storage

Generate a 9-char random alphanumeric string for the flat filename. Use this same ID for both the video file and thumbnail.

```php
// PHP equivalent
\$random = substr(str_shuffle('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'), 0, 9);
```

### 4. Create the Video Record + Place File at Correct Flat Path

```bash
docker exec -w /var/www/html loops-app php artisan tinker --execute="
\$pid = '281620833327845378';  # danang's profile_id
\$src = '/tmp/video.mp4';
\$random = substr(str_shuffle('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'), 0, 9);

echo 'Random ID: '.\$random.PHP_EOL;

# Create the video model
\$model = new App\Models\Video();
\$model->profile_id = \$pid;
\$model->caption = 'Your caption here #hashtag';
\$model->size_kb = intval(ceil(filesize(\$src) / 1024));
\$model->is_sensitive = true;       # NSFW toggle
\$model->comment_state = 4;          # 4 = comments on
\$model->can_download = false;
\$model->can_embed = false;
\$model->can_duet = false;
\$model->can_stitch = false;
\$model->contains_ai = false;
\$model->contains_ad = false;
\$model->lang = 'en';
\$model->media_metadata = ['size' => ceil(filesize(\$src) / 1024), 'name' => 'video.mp4', 'mime' => 'video/mp4'];
\$model->duration = 52;   # seconds - MEASURE CORRECTLY
\$model->width = 1920;
\$model->height = 1080;

\$model->save();
echo 'Created video ID: '.\$model->id.PHP_EOL;

# ⚠️ IMPORTANT: Copy to flat file, NOT subdirectory
# Storage path: storage/app/public/{random_id}.mp4
# vid field: just the random string (no path, no extension)
# uri field: videos/{random_id}.mp4
\$destPath = storage_path('app/public/'.\$random.'.mp4');
copy(\$src, \$destPath);
echo 'Copied to: '.\$destPath.PHP_EOL;

# Set fields — vid is JUST the random string, not a full path
\$model->vid = \$random;
\$model->uri = 'videos/'.\$random.'.mp4';
\$model->vid_optimized = \$random;  # CRITICAL: must match vid or API returns 500
\$model->processing_status = 'processed';
\$model->has_processed = true;
\$model->status = 2;       # 2 = published
\$model->save();

# Update profile video count
\$profile = App\Models\Profile::find(\$pid);
if(\$profile) {
    \$profile->video_count = \$profile->videos()->count();
    \$profile->save();
}

# Sync hashtags from caption
\$model->syncHashtagsFromCaption();
echo 'Done! ID: '.\$model->id.PHP_EOL;
echo 'VID: '.\$model->vid.PHP_EOL;
"
```

### 5. Generate & Set Thumbnail

```bash
# Extract frame at 3s into a jpg alongside the video file
docker exec loops-app ffmpeg -i /tmp/video.mp4 -ss 00:00:03 \
  -frames:v 1 -vf "scale=640:360" /var/www/html/storage/app/public/${RANDOM_ID}.jpg -y

# Update the video record with thumbnail info
docker exec -w /var/www/html loops-app php artisan tinker --execute="
\$v = App\Models\Video::find(VIDEO_ID);
\$v->thumbnail_path = \$v->vid.'.jpg';  # just filename, no path
\$v->has_thumb = true;
\$v->save();
echo 'Thumbnail set: '.\$v->thumbnail_path.PHP_EOL;

# Clear media cache so API picks up the changes
App\Services\VideoService::getMediaData(\$v->id, true);
echo 'Cache cleared'.PHP_EOL;
"
```

Replace `VIDEO_ID` and `RANDOM_ID` with actual values.

### 6. Fix OAuth Passport Keys (if API returns "Invalid key supplied" or 500)

A fresh Loops install often lacks OAuth passport keys. Without them, the `VideoResource` → `AccountService::compact()` → `ProfileResource` chain fails with "Invalid key supplied" from `league/oauth2-server/src/CryptKey.php`.

```bash
docker exec -w /var/www/html loops-app php artisan passport:keys --force
docker exec -w /var/www/html loops-app php artisan cache:clear
```

After generating keys, the API endpoint `GET /api/v1/video/{id}` should return proper JSON instead of `{"message": "Server Error"}`.

### 7. Verify

```bash
# Direct file access (flat path, no nested dirs)
curl -s -o /dev/null -w "%{http_code}" \
  "https://loops.privseai.com/storage/${RANDOM_ID}.mp4"
# Should return 200

# Thumbnail
curl -s -o /dev/null -w "%{http_code}" \
  "https://loops.privseai.com/storage/${RANDOM_ID}.jpg"
# Should return 200

# API endpoint
curl -s "https://loops.privseai.com/api/v1/video/${VIDEO_ID}" \
  -H "Accept: application/json"
# Should return full video JSON data

# Web page
curl -s -o /dev/null -w "%{http_code}" \
  "https://loops.privseai.com/videos/${VIDEO_ID}"
# Should return 200

# Short URL (uses hashid)
curl -s -o /dev/null -w "%{http_code}" \
  "https://loops.privseai.com/v/${SHORTCODE}"
# Should return 200, SHORTCODE from: \$v->hashid()

# User profile
curl -s -o /dev/null -w "%{http_code}" \
  "https://loops.privseai.com/danang"
```

### 8. Storage Link

Verify the `public/storage` symlink exists in the app container:

```bash
docker exec loops-app ls -la /var/www/html/public/storage
# Should show: lrwxrwxrwx ... public/storage -> /var/www/html/storage/app/public
```

If missing: `docker exec loops-app php artisan storage:link`

## Pitfalls

- **🎯 STORAGE FORMAT IS THE #1 GOTCHA**: Videos are stored as FLAT files directly under `storage/app/public/`. The `vid` field is JUST the random string (e.g., `9Zp3Hd8iI`), NOT a path. `uri` is `videos/{vid}.mp4`. Do NOT store in `public/videos/{profile_id}/{video_id}/` subdirectories — that format breaks the API's `Storage::disk('s3')->url($vid_optimized)` call.
- **`vid_optimized` must be set** to the same value as `vid`. If null, the `VideoService::getMediaData()` → `Storage::disk('s3')->url(null)` throws `TypeError: PathPrefixer::prefixPath()... must be of type string, null given`, which surfaces as `{"message":"Server Error"}` from the API.
- **`has_thumb` defaults to 0** — must explicitly set to `true` after creating thumbnail. Otherwise the resource falls back to placeholder image.
- **`thumbnail_path` format**: Just `{vid}.jpg` (e.g., `9Zp3Hd8iI.jpg`), NOT a full path. The `VideoService::getMediaData()` constructs the URL as `Storage::disk('s3')->url($thumbnail_path)`.
- **OAuth passport keys** are required for the `VideoResource` to render. Run `php artisan passport:keys --force` if the API returns 500 with "Invalid key supplied".
- **Cache invalidation**: After creating/updating a video via tinker, call `App\Services\VideoService::getMediaData($video->id, true)` to clear the cached media data — otherwise the old (broken) data persists for up to 6 hours.
- `storage_path()` inside tinker resolves to the app container's filesystem (`/var/www/html/storage`), not the host. Always use `docker exec` to run tinker.
- Setting `processing_status = 'processed'` and `status = 2` skips the job queue. The video won't go through `VideoThumbnailJob` or `VideoOptimizeJob`. For production videos triggered through the normal flow, use the API instead.
- `is_sensitive = true` prevents the video from appearing in feeds for users who filter sensitive content. Set appropriately.
- After upload, the video appears on the user's profile page at `loops.privseai.com/{username}`.
- To change password for API login: `$user->password = bcrypt('newpass'); $user->save();`
- The `getObjectUrl()` format is `https://loops.privseai.com/ap/users/{profile_id}/video/{video_id}` — this is the ActivityPub object URL, not the playback URL.
- The API returns media `src_url` as an S3/MinIO URL (e.g., `http://185.55.243.225:9005/loops/{vid}`) — this is constructed by `Storage::disk('s3')->url($vid_optimized)` and requires the file to exist on MinIO. If the file is only in local storage, the src_url won't resolve. For local-only files, the video file is still accessible via the direct storage URL (`https://loops.privseai.com/storage/{vid}.mp4`).
