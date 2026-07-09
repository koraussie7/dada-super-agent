# TikTok-Style Static HTML Video Feed

Create a full-screen, vertical-swipe TikTok-style video feed using **vanilla HTML/CSS/JS** — no Flutter, no React, no framework. Serves as a static page behind Caddy's `file_server`.

## Architecture

```
Browser → Caddy file_server → /var/www/dada-nav/videos/index.html
                                  ↓
                              <video> elements from S3 (RustFS / MinIO)
```

## When to Use

- User wants TikTok-style video browsing without login
- Videos are stored in S3 (RustFS, MinIO) accessible via HTTP
- You need a lightweight, zero-dependency video feed
- The Flutter app is too heavy or doesn't apply (wrong codebase)
- User says "똑같다" (it's the same) after Flutter changes → check if they're looking at a static HTML page instead

## Complete Page Structure

### HTML

```html
<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>Loops - DADA</title>
<style>
  /* --- Critical CSS --- */
  html,body{background:#000;color:#fff;overflow:hidden;height:100%;width:100%;margin:0}
  #feed{height:100vh;width:100vw;overflow-y:scroll;scroll-snap-type:y mandatory;-webkit-overflow-scrolling:touch}
  .slide{height:100vh;width:100vw;scroll-snap-align:start;position:relative;background:#000;overflow:hidden}
  .slide video{width:100%;height:100%;object-fit:cover;position:absolute;top:0;left:0}
  .slide .thumb{position:absolute;width:100%;height:100%;object-fit:cover;z-index:1;transition:opacity .5s}
  .slide .thumb.hidden{opacity:0}
</style>
</head>
<body>
<div id="feed"></div>
<script>
// Video data array: {id, caption, duration}
const VIDEOS = [...]; // generated or hardcoded from S3

const BASE = 'https://domain.com/s3/bucket/path';

// Render all slides
document.getElementById('feed').innerHTML = VIDEOS.map((v,i)=>`
  <div class="slide" data-index="${i}">
    <img class="thumb" src="${BASE}/${v.id}.jpg" loading="lazy">
    <video preload="none" playsinline muted loop poster="${BASE}/${v.id}.jpg" src="${BASE}/${v.id}.mp4"></video>
  </div>
`).join('');

// Detect active slide via IntersectionObserver (pixel-precise)
const observer = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      playVideo(parseInt(entry.target.dataset.index));
    }
  });
}, { threshold: 0.7 });
document.querySelectorAll('.slide').forEach(el => observer.observe(el));

function playVideo(idx) {
  document.querySelectorAll('.slide video').forEach((v,i)=>{
    if (i === idx) {
      v.preload = 'auto';
      setTimeout(() => { v.play().catch(()=>{}); v.muted = false; }, 200);
    } else {
      v.pause();
      v.currentTime = 0;
      v.preload = 'none';
    }
  });
}
</script>
</body>
</html>
```

### Key CSS Properties

| Property | Purpose |
|----------|---------|
| `scroll-snap-type: y mandatory` | Forces snap-to-slide on scroll end |
| `scroll-snap-align: start` | Each slide aligns to top on snap |
| `object-fit: cover` | Video fills screen, cropping edges |
| `height: 100vh; width: 100vw` | Each slide = exactly one viewport |
| `overflow: hidden` on body | No double scrollbars |
| `-webkit-overflow-scrolling: touch` | Smooth iOS momentum scrolling |

### Key JS Features

| Technique | Purpose |
|-----------|---------|
| `IntersectionObserver({ threshold: 0.7 })` | Detects which slide is 70%+ visible |
| `preload: 'none'` on inactive videos | Saves bandwidth — only load visible video |
| `v.play().catch(()=>{})` | Silent autoplay fallback (CSP/gesture issues) |
| `v.muted = false` after play starts | Unmute only after autoplay begins (browser policy) |
| `setTimeout(play, 200)` | Delay playback slightly for smooth scroll feel |
| `thumb.hidden` class on `canplay` event | Fade out thumbnail once video is ready |

## Overlay UI Components

Add these Positioned elements on top of the feed for TikTok-style UX:

### Top Bar + Navigation
```html
<div class="top-bar">
  <a href="/" class="logo">DADA</a>
  <div class="nav-links">
    <a href="/">🏠 홈</a>
    <a href="/videos/" class="active">🎬 Videos</a>
    <a href="/posts/">📝 게시물</a>
  </div>
</div>
```
CSS: `position:fixed; top:0; z-index:10; background:linear-gradient(180deg,rgba(0,0,0,.6),transparent)`

### Right Action Buttons (Like, Share)
```html
<div class="actions">
  <button id="likeBtn">♡<span class="count">0</span></button>
  <button onclick="shareVideo()">↗</button>
</div>
```
CSS: `position:fixed; right:12px; bottom:140px; z-index:10; display:flex; flex-direction:column; gap:18px`

**Like persistence:** Save to `localStorage`:
```javascript
let likes = JSON.parse(localStorage.getItem('loops_likes')||'{}');
likes[id] = !likes[id];
localStorage.setItem('loops_likes', JSON.stringify(likes));
```

### Bottom Info Strip
```html
<div class="info">
  <div class="title">🔥 오늘의 핫클립 #shorts</div>
  <div class="sub">0:15 · Loops</div>
</div>
```
CSS: `position:fixed; left:16px; right:80px; bottom:50px; z-index:10`

### Bottom Gradient
```css
.bottom-gradient{position:fixed;bottom:0;left:0;right:0;height:35vh;z-index:9;
  background:linear-gradient(0deg,rgba(0,0,0,.7),transparent);pointer-events:none}
```

### Progress Bar
```html
<div class="progress"><div class="bar" id="progressBar"></div></div>
```
CSS: `position:fixed; top:0; left:0; right:0; height:2px; z-index:20;`
Update: `document.getElementById('progressBar').style.width = ((currentIndex+1)/VIDEOS.length*100)+'%'`

### Keyboard Navigation
```javascript
document.addEventListener('keydown', (e)=>{
  if (e.key === 'ArrowDown' || e.key === 'ArrowRight') {
    document.querySelectorAll('.slide')[currentIndex+1]?.scrollIntoView({behavior:'smooth'});
  } else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') {
    document.querySelectorAll('.slide')[currentIndex-1]?.scrollIntoView({behavior:'smooth'});
  }
});
```

## Video Source — S3 / RustFS

Videos and thumbnails stored in S3-compatible storage (RustFS, MinIO). Serve through Caddy:

```caddyfile
# RustFS S3 proxy
handle_path /s3/bucket/* {
    rewrite * /bucket{path}
    reverse_proxy http://127.0.0.1:9000
}
```

URL pattern: `https://domain.com/s3/bucket/path/{id}.mp4` (video) / `{id}.jpg` (thumbnail)

## Data Extraction: From Existing HTML to JS Array

When converting an existing grid-based video page to TikTok feed:

```bash
python3 << 'PYEOF'
import json, re
with open('existing.html') as f:
    html = f.read()

videos = []
pat = r'loops/v/([^"]+)"[^>]*>.*?video-thumb[^>]*>.*?src="([^"]+)"[^>]*alt="([^"]*)"[^>]*>.*?video-duration[^>]*>([^<]+)<'
for m in re.finditer(pat, html, re.DOTALL):
    vid, thumb, caption, duration = m.groups()
    videos.append({'id': vid, 'caption': caption.strip(), 'duration': duration.strip()})

print(f"const VIDEOS = {json.dumps(videos, indent=2, ensure_ascii=False)};")
print(f"// Total: {len(videos)} videos")
PYEOF
```

## Caddy Setup for Static Feed

```caddyfile
# In your Caddyfile:
redir /videos /videos/ 308
handle_path /videos/* {
    root * /var/www/path/to/videos
    file_server
}
```

### Critical: `redir` BEFORE `handle_path`

`handle_path /path/*` matches both `/path/` and `/path/something` but does NOT match the exact path `/path` (no trailing slash).

**Correct order:**
```caddyfile
redir /videos /videos/ 308       # /videos → /videos/
handle_path /videos/* {           # matches /videos/ and subpaths
    root * /var/www/...
    file_server
}
```

Without the `redir`, visiting `/videos` silently falls through to the root handler (often Flutter's index.html or a 404).

### WARNING: `redir` vs `handle_path` ordering in Caddy

`handle_path` always evaluates BEFORE `redir` IN THE SAME SITE BLOCK, **even if `handle_path` appears physically after `redir`**. This is because Caddy groups directive types. This can cause subtle bugs:

- ✅ Works: `redir /path /other 308` → user visits `/path`, gets redirected to `/other`
- ✅ Works: `handle_path /path/* { ... }` → user visits `/path/`, content served
- ❌ Broken: Trying to redirect `/social` to `/posts/` when `handle_path /social/*` exists in the same block — `handle_path` catches `/social` first

**To redirect a path that also has a `handle_path`:** You must make the redirect target different from the `handle_path` prefix. Or use a separate approach (e.g., change the `handle_path` to serve at the target path directly).

## Pitfalls

| Symptom | Cause | Fix |
|---------|-------|-----|
| Videos don't autoplay on iOS | iOS requires user gesture + `muted` | Start videos muted (`<video muted>`), user can unmute via UI |
| Black flash between slides | Video hasn't loaded yet | Use `poster` attribute on `<video>` with thumbnail URL |
| Scroll feels janky | Too many videos preloading | Only set `preload='auto'` on visible slide; keep others `preload='none'` |
| Thumbnail stays visible over video | Video `canplay` event not firing | Add CSS `transition: opacity .5s` + hide thumb on `canplay` |
| Cloudflare 525 on video files | S3 proxy not in Caddyfile | Add `handle_path /s3/*` with `reverse_proxy` to RustFS/MinIO |
| Wrong page served at `/videos` | Missing `redir` for trailing slash | Add `redir /videos /videos/ 308` before `handle_path` |
| Nav script (`dada-nav.js`) not injected | Page is static HTML, not Mastodon template | Add nav HTML directly to the page's `<header>` — don't rely on Mastodon injection for non-Mastodon pages |
| "아무것도 안나와" on mobile | User is on root `/` which shows Mastodon login-required page | Change root to serve static content (posts feed, video feed) instead |
