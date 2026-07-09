# TikTok-Style Full-Screen Video Feed

Full-screen vertical swipe feed (like TikTok/Instagram Reels/YouTube Shorts) for the DADA-AI Flutter app.

## Architecture

```
LoopsScreen (PageView, vertical scroll)
  └── FullScreenVideoPage × N (one per video)
       ├── TikTokVideoPlayer (full-screen mode)
       └── Overlay UI (top gradient, right action buttons, bottom info strip)
```

## Key Components

### `loops_screen.dart` — Main Feed Screen
- Uses `PageView.builder` with `scrollDirection: Axis.vertical`
- Each page is the full screen height
- `PageController` tracks current page index
- Only the active page renders video (others are lazy-loaded via `isActive`)
- Video URL + overlay controls rendered inside `FullScreenVideoPage`

### `FullScreenVideoPage` (inside loops_screen.dart)
- Full-screen `Stack` with:
  - `TikTokVideoPlayer(videoUrl, isFullScreen: true)` — fills entire screen
  - Top gradient + "Loops" badge (tappable to toggle UI)
  - Right action buttons: Like, Comment, Share
  - Bottom info strip: Creator avatar, title, description, DADA rewards, view count
  - Bottom gradient for text readability
- Tap to toggle overlay UI visibility
- Like button with count (local state, no API call yet)

### `tiktok_video_player.dart` — Video Player
- Accepts `isFullScreen` parameter (default: false)
- In full-screen mode: `SizedBox(height: double.infinity)` + `StackFit.expand`
- In full-screen mode: hides its own overlay controls (gradient, action buttons, info strip)
- Uses `video_player` + `chewie` packages
- `ChewieController` with `showControls: false`, `looping: true`
- `BoxFit.cover` for full-screen fill
- Error + loading states with icons

## LoopsService — API Integration

```dart
_baseUrl = ''  // same origin (app.privseai.com)
getFeed() → GET /api/web/feed  (public, no auth)
getVideo(id) → GET /api/v1/video/{id}
```

- Falls back to demo videos when API returns empty/error
- Demo videos use Google sample MP4s (ForBiggerBlazes, etc.)
- `LoopVideo.fromJson()` maps API response fields

## Caddy Proxy Routes (Caddyfile.app)

```caddy
# Loops SPA
handle_path /loops/* {
    reverse_proxy localhost:225
}

# Loops backend API
handle_path /api/web/* {
    reverse_proxy localhost:225
}
handle_path /api/v1/video/* {
    reverse_proxy localhost:225
}
handle_path /api/v1/feed/* {
    reverse_proxy localhost:225
}
```

## Pitfalls

1. **Caddy route ordering**: Loops API routes MUST be defined BEFORE the default `handle` block (SPA catch-all), otherwise all `/api/*` requests get rewritten to `index.html`.
2. **Full-screen sizing**: Use `double.infinity` on the SizedBox + `StackFit.expand` to fill screen. Avoid fixed 16:9 ratio in full-screen mode.
3. **Video package deps**: `video_player` and `chewie` are not declared in `pubspec.yaml` but work via transitive deps. Add them explicitly if the app structure changes.
4. **PageView lazy loading**: The current implementation creates a `TikTokVideoPlayer` for every page, even non-active ones. For better performance with 100+ videos, implement lazy creation/destruction based on `isActive`.
5. **Chewie deprecation**: `chewie` is in maintenance mode. Consider switching to `better_player` or raw `VideoPlayerController` + custom UI for long-term maintainability.
6. **Build errors**: Pre-existing `flutter build web` errors (like `animateTo` named params, nullable peerId) need fixing before the feed changes can be deployed.
