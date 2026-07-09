# Laravel S3 Storage with MinIO / RustFS

When a Laravel application stores files in an S3-compatible object store (MinIO, RustFS, etc.) behind a Caddy reverse proxy, the URL generation involves THREE layers that must agree on the path:

```
Browser ──▶ Caddy (reverse proxy) ──▶ MinIO/RustFS ──▶ Bucket
```

## Architecture

```
┌─────────────────────────────────────────────────────┐
│  Laravel Storage::disk('s3')->url($key)              │
│    = AWS_URL / $key                                  │
│    = https://api.example.com/s3/bucket/$key          │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│  Caddy                                               │
│  handle_path /s3/bucket/* {                          │
│      uri strip_prefix /s3                            │
│      reverse_proxy localhost:9000                    │
│  }                                                   │
│  → proxies to localhost:9000/bucket/$key             │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│  MinIO/RustFS                                        │
│  Bucket: "loops"                                     │
│  File is at: app/public/videos/g8NbPZta6MI.mp4       │
│  → accessed via localhost:9000/loops/app/public/...  │
└─────────────────────────────────────────────────────┘
```

## The Path Mismatch Problem

### Common Setup

Laravel `.env`:
```
AWS_URL=https://api.example.com/s3/loops
AWS_BUCKET=loops
AWS_ENDPOINT=http://rustfs:9000
AWS_USE_PATH_STYLE_ENDPOINT=true
```

Filesystem config (`config/filesystems.php`):
```php
's3' => [
    'driver' => 's3',
    'key' => env('AWS_ACCESS_KEY_ID'),
    'secret' => env('AWS_SECRET_ACCESS_KEY'),
    'bucket' => env('AWS_BUCKET'),
    'url' => env('AWS_URL'),
    'endpoint' => env('AWS_ENDPOINT'),
    'use_path_style_endpoint' => env('AWS_USE_PATH_STYLE_ENDPOINT', false),
]
```

### How `Storage::disk('s3')->url($key)` works

The `url()` method builds: **`AWS_URL/$key`** (no leading slash prefix).

It does NOT use the `root` config key (unlike local disk), and does NOT prepend any bucket prefix. The result is literally:
```
https://api.example.com/s3/loops/app/public/videos/file.mp4
```
when `$key = "app/public/videos/file.mp4"` and `AWS_URL = "https://api.example.com/s3/loops"`.

### Caddy Rewrite

```caddy
@loops_s3 path /s3/loops/*
handle @loops_s3 {
    uri strip_prefix /s3
    reverse_proxy localhost:9000 { ... }
}
```

`strip_prefix /s3` removes the `/s3` prefix, so the request becomes:
```
/loops/app/public/videos/file.mp4
```
which MinIO receives as: bucket `loops`, key `app/public/videos/file.mp4`.

### When It Breaks

**Problem 1: Missing `app/public` prefix in `AWS_URL`**

If `AWS_URL = https://api.example.com/s3/loops`, then:
```
Storage::disk('s3')->url('app/public/videos/file.mp4')
→ https://api.example.com/s3/loops/app/public/videos/file.mp4 ✅
```
But if the DB stores `videos/file.mp4` (without `app/public`):
```
Storage::disk('s3')->url('videos/file.mp4')
→ https://api.example.com/s3/loops/videos/file.mp4
→ Caddy → localhost:9000/loops/videos/file.mp4 ❌ NOT FOUND
```
because the file is actually at `loops/app/public/videos/file.mp4` in the bucket.

**Fix A:** Update `AWS_URL` to include the `app/public` prefix:
```
AWS_URL=https://api.example.com/s3/loops/app/public
```
Now all generated URLs include `app/public`.

**Fix B:** Add `root => 'app/public'` to the S3 disk config. This affects file operations but NOT URL generation (Laravel's S3 `url()` method ignores `root`).

**Problem 2: Legacy short file keys without extension or path prefix**

If the old system stored `vid = "g8NbPZta6MI"` (no path, no extension) but the actual file is at `videos/g8NbPZta6MI.mp4` in the bucket:

```php
// Old: generates wrong URL
$mediaUrl = Storage::disk('s3')->url($video->vid);
// → https://api.example.com/s3/loops/app/public/g8NbPZta6MI ❌ (no videos/ prefix, no .mp4)

// Fix: normalize short keys
$normalizeKey = function ($key) {
    if ($key && !str_contains($key, '/') && !str_contains($key, '.')) {
        return 'videos/' . $key . '.mp4';
    }
    return $key;
};
$mediaUrl = Storage::disk('s3')->url($normalizeKey($vidKey));
// → https://api.example.com/s3/loops/app/public/videos/g8NbPZta6MI.mp4 ✅
```

## Critical: Laravel Config Cache

The `.env` is loaded once at startup and cached in `bootstrap/cache/config.php`. Simply editing `.env` does NOT affect the running application.

### If running natively (PHP-FPM):
```bash
php artisan config:clear
php artisan cache:clear
# restart PHP-FPM
pkill -USR2 php-fpm   # or: service php8.x-fpm restart
```

### If running in Docker:
Docker containers may have `.env` set as:
1. **Bind-mounted** — only specific paths are mounted (check `docker inspect`). The `.env` file itself may NOT be mounted.
2. **Docker Compose `env_file`** — the compose file references `.env` but it's read at container start. Changes require `docker compose up -d` to recreate.
3. **Environment variables in `docker inspect`** — the actual env vars from container start time. Editing the file doesn't change running env.

**Check which applies:**
```bash
docker inspect <container> --format '{{json .Config.Env}}' | python3 -c "import sys,json;[print(e) for e in json.load(sys.stdin) if 'AWS' in e]"
```

**Fix:** Update the env and recreate:
```bash
docker compose up -d    # recreates containers with new .env
```

## Thumbnail URL Pitfall

The `$video->thumbnail` field in Loops/Pixelfed can contain:
- A relative path like `videos/g8NbPZta6MI.jpg` → browser resolves relative to page domain
- A filename like `video-placeholder.jpg` → same issue
- A full S3 URL via `Storage::disk('s3')->url()`

When the file is served via Caddy proxy, relative paths break because the browser resolves them against the FRONTEND domain, not the S3 URL domain.

**Fix:** Always generate full URLs for media in API responses, not relative paths:
```php
// ✅ Full S3 URL
$thumb = Storage::disk('s3')->url($video->thumbnail_path ?? $video->vid);

// ❌ Relative path (breaks on frontend domain)
$thumb = $video->thumbnail;
```

## Verification

```bash
# 1. Check what URL Laravel generates
docker exec <container> php artisan tinker --execute="echo Storage::disk('s3')->url('videos/test.mp4');"

# 2. Check the URL is accessible
curl -s -o /dev/null -w "%{http_code}" "https://api.example.com/s3/loops/app/public/videos/test.mp4"

# 3. Check Caddy headers
curl -s -D- "https://api.example.com/s3/loops/app/public/videos/test.mp4" -o /dev/null | grep -i "access-control\|HTTP"

# 4. Check MinIO directly
curl -s -o /dev/null -w "%{http_code}" "http://localhost:9000/loops/app/public/videos/test.mp4"
```
