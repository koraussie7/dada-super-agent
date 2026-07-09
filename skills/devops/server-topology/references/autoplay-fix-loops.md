# Loops/Pixelfed Video Autoplay Fix

## Problem
Videos on a Loops (Pixelfed fork) instance don't autoplay — they show as static images that require a user click to play.

## Root Cause
The Clappr video player config in Vue components has `autoPlay: false` hardcoded in two files:

- `resources/js/components/Feed/VideoPlayer.vue` — `autoPlay: false` (line ~725)
- `resources/js/components/Feed/VideoPlayerTracking.vue` — `autoplay: false` (line ~738)

Additionally, the page-level components (`index.vue`, `explore.vue`) pass `:auto-play="hasInteracted"` which is initially `false` (no user interaction yet).

## Fix

### 1. Edit source files
```bash
sed -i 's/autoPlay: false/autoPlay: true/' resources/js/components/Feed/VideoPlayer.vue
sed -i 's/autoplay: false/autoplay: true/' resources/js/components/Feed/VideoPlayerTracking.vue
```

The `mute: true` config (already present) satisfies browser autoplay policy — muted videos autoplay without user interaction.

### 2. Rebuild assets

**Option A — Inside running container (preferred):**
```bash
docker exec -u 0 <app-container> bash -c '
  cd /var/www/html
  chown -R www-data:www-data /var/www/html
  npm run build
'
docker restart <app-container>
```

**Option B — On host (if Node.js available):**
```bash
cd /root/<project>
npm run build
docker cp public/build <app-container>:/var/www/html/
docker restart <app-container>
```

### Verification
After rebuild, the HTML page references the new built JS:
```html
<script type="module" src="https://example.com/build/assets/app-<hash>.js"></script>
```

The built minified JS will have the autoplay change (though variable names are uglified).

## How Autoplay Works (Browser Policy)
- Chrome/Safari/Firefox block autoplay of videos WITH AUDIO
- Muted autoplay is ALLOWED (this is how TikTok works)
- Loops player has `mute: true` by default → user taps to unmute
- This is the correct pattern for short-form video feeds
