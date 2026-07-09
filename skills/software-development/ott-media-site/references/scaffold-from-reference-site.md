# Scaffold a Site from an Existing Reference

When a user asks to "clone" or "build something like" an existing site, follow this pipeline to go from reference analysis → functional prototype → production deployment.

## Phase 1: Reference Analysis

Load the target site to understand its structure:

```bash
# Two complementary approaches:
curl -s "$URL" -o /tmp/ref.html && wc -c /tmp/ref.html   # Quick size check
browser_navigate(url="$URL")                                # Visual + interactive elements
```

Key things to extract:
- **Layout sections** (header, hero, feed, rankings, footer)
- **Data sources** (API endpoints in network tab, hardcoded JSON-LD, RSS feeds)
- **Design language** (colors, spacing, card patterns, typography)
- **Tech stack** (Next.js SSR with data in HTML? Vanilla PHP? SPA with API?)

## Phase 2: Data Extraction

Many SSR sites embed their data in the page HTML. The most reliable extraction path:

### Step 1: Find structured data
```python
import re, json
html = open('/tmp/ref.html').read()
# JSON-LD is the cleanest source:
match = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.DOTALL)
if match:
    data = json.loads(match.group(1))
```

### Step 2: Extract visual structure
Use `browser_vision()` to get a human-readable summary of the layout. Cross-reference with the HTML to match class names to visual elements.

### Step 3: Scrape interactive elements
Use `browser_snapshot()` to get the accessibility tree, which often contains ranking data, post titles, stats, and links that are hard to regex from minified HTML.

## Phase 3: Build Pattern (Static HTML First)

Build a **self-contained static HTML file** as the first deliverable. This lets the user review the design before any backend work:

### Template structure
```html
<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Site Name</title>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;700;900&display=swap" rel="stylesheet">
  <!-- ALL CSS INLINED in <style> block -->
  <!-- ALL DATA + RENDERING in <script> block -->
</head>
<body>
  <!-- Header: sticky with backdrop-blur -->
  <!-- Hero section with gradient background -->
  <!-- Content sections rendered by JS -->
  <!-- Footer -->
</body>
</html>
```

### Key CSS patterns for the dark waffleboard-style theme
```css
body { background: #0a0a0f; color: #e4e4e7; font-family: 'Noto Sans KR', sans-serif; }
/* Accent color: #00ffa8 (teal green) */
/* Card pattern: bg: rgba(255,255,255,0.03), border: rgba(255,255,255,0.06), rounded-xl */
/* Hover: bg: rgba(255,255,255,0.06), border-color: rgba(0,255,168,0.2), translateX(4px) */
/* Animation: fadeInUp with staggered delays */
```

### JavaScript rendering pattern
Define all data as inline JS arrays, then render via DOM innerHTML:
```javascript
const posts = [{ rank: 1, community: '에펨코리아', title: '...', views: '1000K', comments: 404 }];
function renderPosts() {
  document.getElementById('list').innerHTML = posts.map(p => `
    <div class="post-card animate-in">
      <div class="post-rank">${p.rank}</div>
      <span class="post-community">${p.community}</span>
      <div class="post-title">${p.title}</div>
    </div>
  `).join('');
}
```

## Phase 4: Backend + Deployment

### Option A: Standalone Flask server
```python
from flask import Flask, send_from_directory, jsonify
app = Flask(__name__, static_folder='static')
@app.route('/')  # serve index.html
@app.route('/api/posts')  # JSON API for dynamic data
```

Run via the Hermes venv python (where Flask is installed):
```bash
/root/.hermes/hermes-agent/venv/bin/python3 server.py
```

### Option B: Integrate into existing Loops (Vue) project

1. **Create a Vue component** at `resources/js/pages/BestodayPage.vue`:
   - Wrap in `<MainLayout>` (loops convention)
   - Use Tailwind utility classes (loops uses Tailwind)
   - Use `bg-[#0a0a0f]`, `text-[#e4e4e7]`, `text-[#00ffa8]` for the dark theme
   - Use `bg-white/[0.03]`, `border-white/[0.06]` for card backgrounds
   - Define all data in `<script setup>` as Vue `ref()` arrays

2. **Add a route** in `resources/js/routes/index.js`:
   ```javascript
   {
       path: '/bestoday',
       name: 'bestoday',
       component: () => import('~/pages/BestodayPage.vue'),
       meta: { requiresAuth: false }
   }
   ```

3. **Deploy to the Docker container** (typically on a remote server):
   ```bash
   # Copy files to the server where the Docker containers run
   scp -P 2222 BestodayPage.vue root@remote:/root/loops/resources/js/pages/
   
   # Build inside the container
   ssh root@remote "docker exec loops-app npm run build"
   ```

## Phase 5: Verify

- Open the URL in a browser to verify layout
- Check responsive behavior (mobile, tablet, desktop)
- Verify animation timing and hover states
- Confirm the page loads under the deployed domain

## Pitfalls

- **Flask may not be globally installed.** Use the Hermes venv python: `/root/.hermes/hermes-agent/venv/bin/python3`
- **Vue components in loops use Tailwind** — NOT the custom CSS approach from the static HTML. Convert `bg`, `text`, `border`, `rounded` classes to Tailwind equivalents.
- **Docker build inside container** — the `loops-app` container runs as `www-data`. `npm install` may need root first, then chown.
- **loops `MainLayout`** already provides nav/sidebar — the Vue component only needs the main content area. Don't add a separate header/logo.
- **loops uses `@` imports** — `import MainLayout from '@/layouts/MainLayout.vue'`
