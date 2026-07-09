# Loops HLS + P2P Media Loader Modification Plan

> Created: 2026-05-22 — Forked joinloops/loops-server to koraussie7/loops-server
> GitHub: https://github.com/koraussie7/loops-server (AGPL-3.0)

## Motivation

Loops currently streams MP4 directly via video.js (central server only). Adding HLS + P2P will:
- Enable adaptive bitrate streaming (quality adjusts to connection speed)
- Distribute load via P2P (WebTorrent) for popular content
- Reduce server bandwidth costs

## Architecture

```
AS-IS:  Server ──MP4──▶ video.js → user
TO-BE:  Server ──HLS (.m3u8 + .ts)──▶ hls.js + p2p-media-loader → user
                                       ↕ P2P (WebTorrent)
                                      other viewers
```

## Current Stack

| Component | Current | Target |
|-----------|---------|--------|
| Player | video.js | hls.js + p2p-media-loader-hlsjs |
| Protocol | Direct MP4 | HLS (.m3u8 + .ts segments) |
| P2P | ❌ None | ✅ WebTorrent via p2p-media-loader-core |
| Adaptive bitrate | ❌ | ✅ |
| Video format | 720p MP4 | 720p HLS (multi-bitrate optional) |

## Backend Changes

### 1. HLS Conversion in VideoOptimizeJob.php

File: `/var/www/html/app/Jobs/Video/VideoOptimizeJob.php`

After the existing 720p MP4 export, add HLS export:

```php
// After MP4 optimization finishes and $name is set...
$hlsPath = str_replace('.720p.mp4', '.m3u8', $name);
FFMpeg::fromDisk('s3')->open($name)
    ->exportForHLS()
    ->addFormat($format)  // X264
    ->toDisk('s3')
    ->save($hlsPath);

// Store HLS flag
$video->has_hls = true;

// Store HLS URL (or generate from vid pattern)
$video->vid_hls = $hlsPath;
$video->save();
```

### 2. Database Migration

Add `vid_hls` column to `videos` table:

```sql
ALTER TABLE videos ADD COLUMN vid_hls varchar(500) DEFAULT NULL AFTER vid_optimized;
```

### 3. API Response Update

In `VideoResource.php`, include the HLS URL when available:

```php
'video_hls' => $this->has_hls ? Storage::disk('s3')->url($this->vid_hls) : null,
```

## Frontend Changes

### 1. Install Dependencies

```bash
cd /var/www/html
npm install hls.js
npm install p2p-media-loader-core p2p-media-loader-hlsjs
npm run build
```

### 2. Modify VideoPlayerTracking.vue

File: `/var/www/html/resources/js/components/Feed/VideoPlayerTracking.vue`

**Replace the video.js implementation:**

```vue
<template>
  <!-- Remove: <source :src="videoUrl" type="video/mp4" /> -->
  <!-- Keep the <video> element but remove video-js classes -->
  <video ref="videoRef" playsinline :muted="isMuted" class="h-full w-full object-contain"></video>
</template>

<script setup>
import Hls from 'hls.js';
import { initHlsJsPlayer } from 'p2p-media-loader-hlsjs';

const videoRef = ref(null);

// Initialize P2P engine
const p2pEngine = initHlsJsPlayer({
  core: {
    swarmId: 'loops-p2p',
    trackerAnnounce: [
      'wss://tracker.novage.com.ua/announce',
      'wss://tracker.files.fm:7073/announce',
      'wss://tr.burnaby.ga/announce',
    ],
  }
});

onMounted(() => {
  const video = videoRef.value;
  if (!video) return;

  if (props.video.hasHls && Hls.isSupported()) {
    const hls = new Hls({
      ...p2pEngine.setupHlsJsConfig(),
      maxBufferLength: 30,
      maxMaxBufferLength: 60,
    });
    hls.loadSource(props.video.videoHlsUrl);
    hls.attachMedia(video);
    hls.on(Hls.Events.MANIFEST_PARSED, () => {
      video.play().catch(() => {});
    });
  } else {
    // Fallback to MP4
    video.src = props.video.videoUrl;
  }
});
</script>
```

### 3. VideoResource Update

In `/var/www/html/app/Http/Resources/VideoResource.php`, add HLS support field:

```php
'has_hls' => $this->has_hls,
'video_hls' => $this->has_hls ? Storage::disk('s3')->url($this->vid_hls) : null,
```

## LoopVideo Model Update (Flutter)

File: `/root/liberty-reach/flutter_app/services/loops_service.dart`

```dart
class LoopVideo {
  // ... existing fields ...
  final bool hasHls;
  final String? videoHlsUrl;

  factory LoopVideo.fromJson(Map<String, dynamic> json) => LoopVideo(
    // ... existing ...
    hasHls: json['has_hls'] as bool? ?? false,
    videoHlsUrl: json['video_hls'] as String?,
  );
}
```

## Docker Build & Deploy

```bash
# Build new image
docker build -t loops-hls:latest .

# Stop and replace container
docker stop loops-app
docker rm loops-app
docker run -d --name loops-app \
  --restart always \
  -p 8080:8080 \
  -v loops-storage:/var/www/html/storage \
  loops-hls:latest
```

## Verification

1. Upload a test video → wait for optimization job
2. Check `videos.has_hls = true` in DB
3. API response includes `video_hls` URL
4. Flutter app shows video with HLS + P2P
5. Monitor P2P swarm via p2p-media-loader debug logs

## Pitfalls

- ⚠️ HLS conversion increases processing time (∼30% longer per video)
- ⚠️ Storage doubles (MP4 + HLS segments coexist)
- ⚠️ P2P only helps for videos with concurrent viewers (>2 simultaneous)
- ⚠️ First viewer always gets HTTP-only (no peers yet)
- ⚠️ WebTorrent may be blocked on restrictive networks (corporate/school WiFi)
- ⚠️ p2p-media-loader tracker servers may go down — configure fallback trackers
- ⚠️ Video.js removal means losing some player UI features — reimplement if needed
