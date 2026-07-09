# Loops Debugging Recipes

## Recipe: Video API returns 500 with no new error log

### Symptoms
- `GET /api/v1/video/{id}` returns `{"message":"Server Error"}`
- No new entry in `storage/logs/laravel-*.log` after the request
- Tinker works fine: `VideoService::getMediaData('{id}', true)` succeeds

### Root cause
The error IS logged, but under a timestamp from when the cache was populated. Clear the cache with `getMediaData($id, true)` and check the log again.

### Resolution path
1. Check `vid_optimized` — must match `vid` for local storage
2. Check `thumbnail_path` — must be set and valid
3. Clear media cache: `VideoService::getMediaData($id, true)`
4. If errors persist, generate OAuth keys: `php artisan passport:keys --force`

---

## Recipe: "PathPrefixer::prefixPath(): Argument #1 ($path) must be of type string, null given"

### Full error
```
League\Flysystem\PathPrefixer::prefixPath(): Argument #1 ($path) must be of type string, null given
#0 /vendor/laravel/framework/src/Illuminate/Filesystem/AwsS3V3Adapter.php:52
#1 /app/Services/VideoService.php:91
```

### Root cause
`$video->vid_optimized` is null. The `VideoService::getMediaData()` cache closure calls `Storage::disk('s3')->url(null)` which throws this TypeError.

### Fix
```php
// In VideoService.php
$model->vid_optimized = $model->vid;  // For local storage, matches vid
```

---

## Recipe: Video page loads (HTTP 200) but shows 404

### Symptoms
- Browser shows Loops 404 page
- `curl` returns HTTP 200 with the Vue SPA HTML
- API check reveals: `GET /api/v1/video/{id}` returns error

### Possible causes

1. **OAuth keys missing** — `php artisan passport:keys --force`
2. **`vid_optimized` null** — causes `VideoService` crash
3. **`is_sensitive = true`** — frontend hides video behind content warning
4. **Profile not active** — `$video->profile->status != 1` causes 404

---

## Recipe: Video upload via API returns 500

### Symptoms
- `POST /api/v1/studio/upload` returns 500
- Horizon logs show job failures

### Check
1. S3/MinIO credentials: `config('filesystems.disks.s3')`
2. Bucket exists: `mc ls loops/`
3. Passport keys: `php artisan passport:keys --force`
4. Maximum file size: configured in .env as `PHP_UPLOAD_MAX_FILE_SIZE=100M`

---

## Recipe: "Invalid key supplied"

### Full error
```
LogicException: Invalid key supplied at /vendor/league/oauth2-server/src/CryptKey.php:77
```

### Fix
```bash
docker exec -w /var/www/html loops-app php artisan passport:keys --force
```

This happens after fresh deployment, volume wipe, or missing `storage/oauth-*.key` files.

---

## Recipe: Video file in storage but S3 URL returns 500

### Symptoms
- Direct file: `https://{domain}/storage/{fid}.mp4` → HTTP 200
- S3 URL: `http://{minio-ip}:9005/loops/{fid}` → HTTP 500

### Root cause
File is stored locally only (`is_local = 1`) but `VideoService` constructs S3 URLs. The MinIO bucket doesn't have the file.

### Fix (two options)
1. **Upload to S3** — Copy file to MinIO bucket
2. **Patch VideoService** — Use local URLs for local videos (see main SKILL.md)

For option 2, edit inside the container:
```bash
docker exec -it loops-app bash
# Edit /var/www/html/app/Services/VideoService.php
# Replace Storage::disk('s3')->url(...) with conditional local URL
```
