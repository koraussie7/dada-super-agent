# Loops Video Embed Player Setup

## Overview
The Loops platform provides a SSR video player page at `/p/{hashId}` for Mastodon `twitter:player` embeds, served by Laravel's `ObjectController@showVideoPlayer`.

## Files

| File | Path |
|------|------|
| Controller | `/root/loops-fork/app/Http/Controllers/ObjectController.php` (method `showVideoPlayer` line 122+) |
| View | `/root/loops-fork/resources/views/player.blade.php` |
| Route | `/root/loops-fork/routes/web.php`: `Route::get('p/{hashId}', [ObjectController::class, 'showVideoPlayer'])` |

## Video Source Construction

The controller builds the video URL from the database `vid` field and S3 endpoint:

```php
$s3Base = rtrim(config('filesystems.disks.s3.url'), '/');
// AWS_URL=https://api.privseai.com/s3/loops
$vidKey = $video->vid_optimized ?: $video->vid;
if ($vidKey && !str_contains($vidKey, '/') && !str_contains($vidKey, '.')) {
    $vidKey = 'videos/' . $vidKey . '.mp4';
}
$videoSrc = $s3Base . '/app/public/' . $vidKey;
```

### S3 File Path Logic

| `vid` format | Example | `$vidKey` after processing | Final URL |
|---|---|---|---|
| Bare YouTube ID | `0GNICYjMxJQ` | `videos/0GNICYjMxJQ.mp4` | `/s3/loops/app/public/videos/0GNICYjMxJQ.mp4` |
| Long path (full path) | `videos/287004824447709185/zyTn9HQv1Nhr...mp4` | kept as-is (contains `/`) | `/s3/loops/app/public/videos/287004824447709185/zyTn9...mp4` |
| Old tiktok style | `tiktok_7644122901096205576` | `videos/tiktok_7644122901096205576.mp4` | NOT in `videos/` dir in S3 — in `tiktok/` dir instead |
| xnxx style | `xnxx_a80500d4` | `videos/xnxx_a80500d4.mp4` | Local storage only, not synced to S3 |

## Thumbnail Path Fix (Applied 2026-06-01)

**Original code (broken):**
```php
} elseif ($video->thumbnail_path) {
    $thumb = $s3Base . '/app/public/' . $video->thumbnail_path;
}
```
Problem: `thumbnail_path` for YouTube videos is `0GNICYjMxJQ.jpg` (no `videos/` prefix), but the file lives at `videos/0GNICYjMxJQ.jpg` in S3. The path was missing the `videos/` directory.

**Fixed code:**
```php
} elseif ($video->thumbnail_path) {
    if (str_contains($video->thumbnail_path, '/')) {
        $thumb = $s3Base . '/app/public/' . $video->thumbnail_path;
    } else {
        $thumb = $s3Base . '/app/public/videos/' . $video->thumbnail_path;
    }
}
```
If `thumbnail_path` already contains a directory separator (`/`), use it as-is. Otherwise, prefix with `videos/`.

### thumbnail_path values by video type

| Type | `thumbnail_path` | Final URL after fix |
|---|---|---|
| YouTube ID (`0GNICYjMxJQ`) | `0GNICYjMxJQ.jpg` (no `/`) | `/s3/loops/app/public/videos/0GNICYjMxJQ.jpg` ✅ |
| Long path | `videos/28700.../zyTn9..._thumb_i6kYvYzz.jpg` (has `/`) | `/s3/loops/app/public/videos/28700.../zyTn9..._thumb_...jpg` ✅ |
| xnxx | `public/videos/dada_import/thumbs/xnxx_a80500d4.jpg` (has `/`) | `/s3/loops/app/public/public/videos/dada_import/...` ⚠️ double `public/` |
| tiktok | `tiktok_7644122901096205576.jpg` (no `/`) | `/s3/loops/app/public/videos/tiktok_7644122901096205576.jpg` (file is in `tiktok/` dir — 404) |

## Player View (Created 2026-06-01)

File was MISSING — `return view('player', ...)` called a nonexistent view, causing 404/SPA fallback.

Created at `/root/loops-fork/resources/views/player.blade.php`:
- Minimal HTML5 `<video>` with `playsinline` for iOS Safari
- Poster from S3 thumbnail
- Auto-play attempt with touch-gesture fallback
- `twitter:player` meta tags for Mastodon embed cards
- Full dark background (no UI chrome for clean embed)

## S3/MinIO (RustFS) Infrastructure

- **RustFS container**: `docker ps` shows `rustfs` on port 9000
- **Caddy proxy**: `api.privseai.com/s3/loops/*` → strip `/s3` → proxy to `localhost:9000`
- **Data path**: `/data/loops/` inside rustfs container
- **Bucket**: `loops`
- **Key prefix**: `app/public/`

### Verification

```bash
# Check player page renders
curl -sL "https://loops.privseai.com/p/{hashId}" | head -20

# Verify video source loads
curl -sI "https://api.privseai.com/s3/loops/app/public/videos/{vid}.mp4"

# Verify thumbnail loads
curl -sI "https://api.privseai.com/s3/loops/app/public/videos/{vid}.jpg"

# Check S3 file exists directly
docker exec rustfs find /data/loops -name "{vid}*" -type f 2>/dev/null

# Get hashId from raw video ID
docker exec loops-app php artisan tinker --execute="
echo App\Services\HashidService::safeEncode({raw_id});
"
```
