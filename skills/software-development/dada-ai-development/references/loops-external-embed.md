# Loops.video External Content Integration

Two approaches for integrating Loops.video content into the privseai feed:

## Approach A: Direct MP4 Download (Preferred) ✅

**yt-dlp with generic extractor** successfully downloads Loops.video videos as H.264 MP4s (720x1280, 9:16 vertical).

### Download Command

```bash
yt-dlp -f 0 -o "/root/youtube_shorts/%(id)s.%(ext)s" "https://loops.video/v/{shortcode}"
```

- `-f 0` selects the single available format (720p MP4)
- Output filename uses the video's hash ID by default — rename to shortcode for consistency
- Downloads at 46+ MiB/s (fast)

### Video Properties

| Property | Value |
|----------|-------|
| Codec | H.264 (browser-compatible) |
| Resolution | 720x1280 (9:16 vertical) |
| Audio | AAC |
| Size | ~3-12 MiB per video |
| Cloudflare | Handled automatically by yt-dlp |

### Thumbnail Generation

```bash
ffmpeg -y -i "/root/youtube_shorts/{shortcode}.mp4" -ss 00:00:01 -vframes 1 "/root/youtube_shorts/{shortcode}.jpg"
```

### Feed Integration

Once the MP4 and JPG are in `/root/youtube_shorts/`, they're automatically picked up by both `/home/feed` and `/loops/feed` endpoints (the `_build_loops_entry` function scans the directory). No server code changes needed — just drop the files.

Put all downloaded Loops videos in `/root/youtube_shorts/` alongside the existing YouTube shorts.

## Approach B: Loops Embed.js (External Links) 🔗

Use when direct download fails or for interactive embeds with Loops branding.

### Embed Script

```html
<script async src="https://loops.video/embed.js"></script>
```

### Embed Block

```html
<blockquote class="loops-embed" data-shortcode="ffsU6jYuar" data-theme="dark"
  style="min-width:325px;margin:0 auto;"
  cite="https://loops.video/v/ffsU6jYuar">
  <section><a href="https://loops.video/v/ffsU6jYuar" target="_blank">@teleminer</a></section>
</blockquote>
```

### Dynamic Re-triggering

After inserting embed blocks via JavaScript, re-append the embed.js script:

```js
function refreshLoopsEmbeds() {
  const existing = document.querySelector('script[src*="loops.video/embed.js"]');
  if (existing) {
    const newScript = document.createElement('script');
    newScript.src = existing.src;
    newScript.async = true;
    document.body.appendChild(newScript);
  }
}
```

## Loops.video SPA Data Extraction

### Technique: Browser Console → Pinia Store

The Loops.video frontend is a Vue.js SPA using Pinia for state management. All profile/post data is accessible without auth:

```js
// Step 1: Navigate to profile page
// https://loops.video/@teleminer

// Step 2: Wait for page to fully render, then access Pinia
const pinia = document.querySelector('#app').__vue_app__
  .config.globalProperties.$pinia;

// Step 3: Get profile posts
const profile = pinia.state.value.profile;
const posts = profile.posts;  // 10 per page

// Each post object:
{
  id: "274565102662967963",           // numeric ID
  shortcode: "ffsU6jYuar",            // URL shortcode
  url: "https://loops.video/v/ffsU6jYuar",  // full URL
  caption: "",                         // text caption
  likes: 3,
  comments: 0,
  media: { duration: 38 }             // duration in seconds
}

// Step 4: Load more posts (scroll down triggers API)
// The Pinia store auto-updates when scrolling

// Step 5: Determine aspect ratio from thumbnail URL dimensions
// Load thumbnail img and check naturalWidth/naturalHeight
// 576x1024 = 9:16 portrait (TikTok-style)
// 1024x576 = 16:9 landscape
// 768x576 = 4:3 landscape
```

### API Endpoints (from JS bundle analysis)

| Endpoint | Auth | Description |
|----------|------|-------------|
| `GET /api/v1/feed/account/{username}` | No? | User video feed (paginated) |
| `GET /api/v1/video/{shortcode}` | Yes | Single video detail |
| `GET /api/v1/explore/tag-feed/{tag}` | No? | Tag-based feed |
| `GET /api/v1/account/info/{username}` | Yes | Full profile info |

Note: Many endpoints redirect to `/login` when auth is missing. The Pinia store bypasses this because data is already loaded in the running SPA.

### Loops URL Patterns

| Item | Pattern |
|------|---------|
| Video page | `https://loops.video/v/{shortcode}` |
| Thumbnail | `https://loopsusercontent.com/videos/{userId}/{videoId}/{hash}_thumb_{hash2}.jpg` |
| Avatar | `https://loopsusercontent.com/avatars/{userId}/{filename}` |
| Direct MP4 | Downloadable via yt-dlp (don't attempt direct curl — Cloudflare 403) |
| Embed script | `https://loops.video/embed.js` |

## @teleminer K-pop Feed (10 videos, 2026-05-15)

From @teleminer's 17 videos:
- 15 are 9:16 portrait (576x1024 thumbnails) ✓
- 2 are landscape (768x576 and 1024x576) ✗
- All are under 180s (Loops max is 180s)

The 10 selected entries (first 10 portrait by latest-first order):

| # | Shortcode | Duration | Aspect Ratio |
|---|-----------|----------|--------------|
| 1 | ffsU6jYuar | 38s | 9:16 ✓ |
| 2 | cwwLOScUOP | 24s | 9:16 ✓ |
| 3 | cvppfHBavR | 52s | 9:16 ✓ |
| 4 | ctLS_djW_J | 27s | 9:16 ✓ |
| 5 | cjjCgIbqxS | 60s | 9:16 ✓ |
| 6 | c06vro-mIz | 42s | 9:16 ✓ |
| 7 | c06uipD4Iy | 53s | 9:16 ✓ |
| 8 | c06sZKRSIx | 56s | 9:16 ✓ |
| 9 | c06rZJwTIw | 63s | 9:16 ✓ |
| 10 | c06qY5PMIv | 23s | 9:16 ✓ |

Excluded:
- cjjIFbSDxV (221607437434255481) — 4:3 landscape
- c06xfZdzIA (216201455268674340) — 16:9 landscape + 198s (>3min)

## Pitfalls

- ⚠️ Flutter app uses `/loops/feed` endpoint, not `/home/feed` — update BOTH endpoints when adding content
- ✅ **Approach A (download)** is better for the Flutter app since it provides real MP4 URLs
- ❌ **Approach B (embed)** only works on web pages, not in the Flutter app's native video player
- ⚠️ Don't attempt direct curl to MP4 URLs — Cloudflare returns 403 (but yt-dlp handles this automatically)
- ⚠️ Feed sorting was alphabetical by default — changed to **modification time** (newest first) in 2026-05-15
- ⚠️ The Flutter app reads `video_url` and tries to play it — must be an actual MP4 URL, not a web page
