# Loops Video Upload Limits & Configuration

> Updated: 2026-05-22 — Values found via live server inspection (SettingsFileService.php + php.ini)

## Current Limits

| Limit | Default Value | Configuration Source |
|-------|--------------|---------------------|
| **Max Video Duration** | **180 seconds (3 minutes)** | `app/Services/SettingsFileService.php` → `$settings['media.maxVideoDuration'] ?? 180` |
| **Max Video Size** | **100 MB** | `app/Services/SettingsFileService.php` → `$settings['media.maxVideoSize'] ?? 100` |
| PHP `upload_max_filesize` | 100M | `/etc/php/*/cli/conf.d/` or Docker php.ini |
| PHP `post_max_size` | 100M | Same |
| Flutter upload timeout | 120 seconds | `loops_service.dart` → `.timeout(const Duration(seconds: 120))` |
| Duration DB column type | `smallint unsigned` (max 65535 sec) | MySQL `videos.duration` column |

## How Duration Is Set

1. On upload, `VideoOptimizeJob.php` reads actual video duration via FFmpeg:
   ```php
   $video->duration = $media->getDurationInSeconds();  // line 153
   ```
2. The frontend Upload.vue displays the limit from `appConfig`:
   ```html
   {{ appConfig.media.max_video_duration / 60 }} {{ $t('studio.minutes') }}
   ```
3. `StoreVideoRequest.php` validates size server-side:
   ```php
   $maxSize = data_get($config, 'media.max_video_size', 40);  // fallback 40 MB
   ```

## How to Change Limits

### Via Admin Panel (recommended)

The Loops admin panel at `/admin` has a settings page where `media.maxVideoDuration` and `media.maxVideoSize` can be changed. Changes take effect immediately (stored in DB → cached by `SettingsFileService`).

### Via SettingsFileService (direct)

```bash
# SSH into 110 server
ssh root@185.55.240.110

# Use tinker to update
docker exec -i loops-app php artisan tinker --execute='
  $svc = app(\App\Services\SettingsFileService::class);
  $svc->set("media.maxVideoDuration", 300);  # 5 minutes
  $svc->set("media.maxVideoSize", 200);       # 200 MB
  $svc->flush();
'
```

### Verify Change

```bash
# Check via API
curl http://localhost:8080/api/v1/config | jq '.media'
```

## Related

- Loops is a **short-video platform** (TikTok clone) — not designed for full-length content
- For videos longer than 3 minutes, use **PeerTube** as the companion full-video platform
- The Loops→PeerTube architecture: Loops short clips link to full videos on PeerTube
- PeerTube has NO video length limit — handles full dramas/movies
- See also: `references/external-video-linking.md` for how videos are served to the Flutter app
