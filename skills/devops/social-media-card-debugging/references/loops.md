# Loops Video Platform Card Metadata

Loops-specific implementation details for OG/Twitter card metadata.

## Key Files

| File | Purpose |
|------|---------|
| `resources/views/video.blade.php` | Video card page — OG + Twitter meta tags |
| `resources/views/welcome.blade.php` | Main SPA page (no video card tags) |
| `app/Services/VideoService.php` | `getMediaData()` builds video response with S3 URLs |
| `app/Services/SettingsFileService.php` | `generatePublicConfig()` sets `app.url` from `config('app.url')` |
| `app/Http/Controllers/ObjectController.php` | `showVideo()` routes `v/{hashId}` — returns video or welcome view |
| `resources/js/plugins/axios.js` | `baseURL: appConfig.app.url` — all API calls go here |
| `routes/web.php` | `v/{hashId}` → `ObjectController::showVideo` |

## URL Routing: HID vs VID

Loops uses two hashes for videos:
- **HID** (hashid) — `fFpbgVyx18` → for public URL routing (`/v/{hashId}`)
- **VID** (video ID) — `0GNICYjMxJQ` → for file storage names

```
✅ https://loops.privseai.com/v/fFpbgVyx18  — loads video.blade.php with card tags
❌ https://loops.privseai.com/v/0GNICYjMxJQ — HashidService::safeDecode returns null → falls back to welcome.blade.php (no card tags)
```

`$video->hashid()` gives the correct HID. `$video->vid` is the file storage key only.

## Thumbnail/Video URL Construction

In `VideoService.php` `getMediaData()`:

```php
$s3Base = rtrim(config('filesystems.disks.s3.url'), '/');
// $s3Base = https://api.privseai.com/s3/loops

// Thumbnail:
$thumb = $s3Base . '/app/public/' . $video->thumbnail;
// → https://api.privseai.com/s3/loops/app/public/videos/0GNICYjMxJQ.jpg

// Video:
$mediaUrl = $s3Base . '/app/public/' . $vidKey;
// → https://api.privseai.com/s3/loops/app/public/videos/0GNICYjMxJQ.mp4
```

**Bug pattern:** `$s3Base` was previously used in URL construction before its definition (line order mattered). Ensure `$s3Base = rtrim(...)` is placed BEFORE any URL that uses it.

## Blade Template Structure

`video.blade.php` has a critical `@unless($isNsfw)` block (lines 57-76) that wraps all OG/twitter card tags. If `$videoData['is_sensitive']` is truthy, NO card tags render and only generic app fallback shows.

## Config Chain for API URL

```
.env: APP_URL=https://loops.privseai.com
  → container env (loaded at docker compose up, NOT restart)
    → config/app.php 'url' => env('APP_URL')
      → SettingsFileService::generatePublicConfig() → cached in Cache::put('settings:public', ...)
        → FrontendService::getAppData() → Cache::get('settings:public')
          → welcome.blade.php: window.appConfig = @json(...)
            → resources/js/plugins/axios.js: baseURL: appConfig.app.url
```

### Env Change Procedure

```bash
# 1. Edit .env
# 2. Recreate container (restart is NOT enough)
docker compose up -d

# 3. Clear caches
docker exec loops-app php artisan cache:clear
```

The `AUTORUN_LARAVEL_CONFIG_CACHE: "true"` in docker-compose.yml auto-caches config at startup.

## Caddy Configuration

`loops.privseai.com` is reverse-proxied to docker `loops-app` on port 225:

```caddy
# In /etc/caddy/Caddyfile.part
loops.privseai.com {
    tls admin@privseai.com
    reverse_proxy localhost:225
    encode gzip zstd
}
```

## Mastodon Card Tests

To verify Mastodon card rendering after changes:

```bash
# 1. Post a test status
curl -X POST "https://mastodon.instance/api/v1/statuses" \
  -H "Authorization: Bearer $TOKEN" \
  -F "status=Test https://loops.privseai.com/v/{HID}" \
  -F "visibility=unlisted"

# 2. Check the parsed card
curl -s "https://mastodon.instance/api/v1/statuses/$STATUS_ID" \
  -H "Authorization: Bearer $TOKEN" | python3 -c "import json,sys; d=json.load(sys.stdin); c=d.get('card'); print(f'Type: {c.get(\"type\")}\nHTML: {c.get(\"html\")[:200]}')"
```

Expected: `type: "video"` with an `<iframe>` to the MP4 URL.

## Blank White Page (Main SPA)

If `loops.privseai.com` loads as a blank white page:
1. Check `appConfig.app.url` in HTML source — should be `https://loops.privseai.com` not `https://api.privseai.com`
2. Check all Vite chunk files exist in `public/build/assets/`
3. Check browser console for JS exceptions (Vite dynamic import failures)
4. Registration is `closed` — SPA shows empty feed for unauthenticated users
