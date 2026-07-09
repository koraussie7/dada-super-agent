# DADA Web Platform Architecture

## Overview — Four distinct surfaces

When user says "DADA" or shows a screenshot, identify which surface:

| Surface | URL | Stack | Location |
|---------|-----|-------|----------|
| Mastodon + static HTML | privseai.com | Mastodon (Ruby/React) + vanilla HTML/CSS/JS | Caddy Caddyfile.mastodon |
| Flutter SPA | app.privseai.com | Flutter web (Dart) | /root/DADA-AI/flutter_app/ |
| Loops SPA | privseai.com/loops/ (port 225) | Laravel PHP + Vue.js | Docker loops-app |
| API server | api.privseai.com | Python FastAPI | localhost:8092 |

**Screenshot identification:**
- Bottom nav (홈/Loops/Market/채팅/단톡방) → Flutter app
- Top nav bar (DADA logo + tabs like Videos/Posts/Social) → Mastodon/static pages
- Grid of video thumbnails → Static HTML /videos/ page
- Full TikTok-style player → /videos/ (static HTML) or /loops/ (Vue SPA)

## Static HTML Pages

### /videos/ — TikTok-style Feed
- **Path:** /var/www/dada-nav/videos/index.html
- **Stack:** Pure HTML/CSS/JS, no framework
- **S3 Base URL:** https://privseai.com/s3/loops/app/public/videos/
- **Video files:** {id}.mp4
- **Thumbnails:** {id}.jpg
- **Navigation:** Vertical scroll-snap (CSS scroll-snap-type: y mandatory)
- **Data:** 60 video IDs hardcoded in JS const array
- **Likes:** localStorage key 'loops_likes'
- **S3 Caddy proxy:** handle_path /s3/loops/* { rewrite * /loops{path}; reverse_proxy http://127.0.0.1:9000 }

### /posts/ — aagag.com Feed
- **Path:** /var/www/dada-nav/posts/index.html
- **Generator:** /root/scripts/gen-posts.py (Python, runs every 2min via cron)
- **Source:** Fetches https://aagag.com, parses HTML with regex
- **Auto-refresh:** meta http-equiv="refresh" content="120"
- **Log:** /var/log/posts.log

### /social/ — Mastodon (moved from root)
- **Docker containers:** mastodon-web-1 (port 3000), mastodon-streaming-1 (port 4000), mastodon-sidekiq-1, mastodon-db-1, mastodon-redis-1
- **Caddy:** handle_path /social/* { reverse_proxy http://127.0.0.1:3000 }
- **Moved from root to /social/ when public feed was needed without login**

## DADA Navigation Bar
- **JS:** /var/www/dada-nav/dada-nav.js — injects nav div at page top
- **CSS:** /var/www/dada-nav/dada-nav.css — fixed top, z-index 99999, body padding-top 48px
- **Used by:** Mastodon templates (script injected via Mastodon's HTML layout)
- **NOT used by:** Static HTML pages (they have their own header)

## Caddy Configuration
- **Main file:** /etc/caddy/Caddyfile
- **Domain configs imported:**
  - Caddyfile.mastodon → privseai.com
  - Caddyfile.app → app.privseai.com
  - Caddyfile.part → api.privseai.com
  - Caddyfile.peertube → peertube.kbizhub.com
  - Caddyfile.muhantube → muhantube.com
  - Caddyfile.elk → elk.privseai.com
  - Caddyfile.feedpushr → feedpushr.privseai.com
- **Reload command:** caddy reload --config /etc/caddy/Caddyfile
- **Rule:** New proxy routes go BEFORE the default handle block

## Pitfalls
1. Always identify which surface the user means from screenshots/descriptions before coding
2. Static HTML pages at /videos/ and /posts/ are NOT part of the Flutter project
3. The Mastodon root was moved from / to /social/ — / now serves the posts feed
4. Loops API at /api/web/feed has a 500 error (cache/Cache::remember issue) — video detail API at /api/v1/video/{id} works fine
5. Flutter app at app.privseai.com uses a different main.dart than the one with bottom_nav.dart — bottom_nav.dart is NOT wired into the actual app

## Previous Contents
This file replaces the original flutter-provider-audit.md (provider audit moved to its own file).
