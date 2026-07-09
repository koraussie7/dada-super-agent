# Daily File Listing Page

Pattern for creating a mobile-friendly HTML page that lists today's files from a media directory, served behind Caddy.

## When to Use

- Users need to browse recently-downloaded video/media files
- You want a faster alternative to `file_server browse`'s default directory listing
- The listing needs mobile optimization (scrollable, tapable, readable on phone)
- Only today's files should be shown, not the entire archive

## Architecture

```
cron script (every 15m)
    ↓ generates
today.html  ← static HTML with embedded file list
    ↓ served by
Caddy (file_server at e.g. /puter/)
```

## Dual-URL Pattern (Same File at Multiple Paths)

When the listing needs to appear at multiple URLs (e.g., `ontvkorea.com/today/` and `muhantube.com/puter/`):

**Option A: Symlink** (simplest)
```bash
ln -sf /var/www/html/today.html /root/puter/today.html
```
Then serve both via Caddy:
```caddyfile
handle_path /today/* { root * /var/www/html; try_files {path} /today.html; file_server }
handle_path /puter/* { root * /root/puter; try_files {path} /today.html; file_server }
```

**Option B: Update generator script** to write to both paths in the same run:
```python
OUTPUT1 = '/var/www/html/today.html'
OUTPUT2 = '/root/puter/today.html'
for p in (OUTPUT1, OUTPUT2):
    with open(p, 'w') as f:
        f.write(html)
```

## Caddy `try_files` Pattern

Instead of using `redir` + `handle_path`, serve the listing page directly via:

```caddyfile
handle_path /puter/* {
    root * /path/to/pages
    try_files {path} /today.html
    file_server
}
```

This means: for any path under `/puter/`, try serving the exact file path first, then fall back to `today.html`. Visiting `/puter/` → tries `/path/to/pages/` (directory, no index.html) → falls back to `/path/to/pages/today.html`. No redirect needed.

## Generator Script Pattern

The Python script generates a dark-themed, mobile-optimized HTML page:

```python
import os
from datetime import datetime, timezone
from urllib.parse import quote

VIDEO_DIR = '/data/videos'
OUTPUT = '/var/www/html/today.html'
today = datetime.now(timezone.utc).date()

# Collect today's files by mtime
files = []
for fname in sorted(os.listdir(VIDEO_DIR)):
    if not fname.endswith('.mp4') or fname.startswith('.'):
        continue
    fpath = os.path.join(VIDEO_DIR, fname)
    mtime = datetime.fromtimestamp(os.path.getmtime(fpath), tz=timezone.utc)
    if mtime.date() == today:
        size = os.path.getsize(fpath)
        # ... (categorize by keyword, format size string)
        files.append((fname, size_str, mtime.strftime('%H:%M')))

# Generate styled HTML with inline CSS
html = '''...'''  # dark background, sticky header, file links with size+time
with open(OUTPUT, 'w') as f:
    f.write(html)
```

## Key Design Decisions

| Element | Choice | Why |
|---------|--------|-----|
| **Styling** | Inline CSS (no external deps) | Works offline, no CDN needed |
| **Background** | Dark (`#0a0a0f`) | Readable on phone in low light |
| **Header** | Sticky with backdrop-filter | Always visible while scrolling |
| **Touch targets** | 44px+ height for each item | Easy to tap on mobile |
| **File links** | Direct `https://domain/videos/...` | Caddy serves, no app overhead |
| **Category icons** | Emoji prefix (📰🎬☀️) | Visual scan without loading images |

## Auto-Regeneration via Cron

```bash
# Create a no_agent cron job that runs the Python script every 15 minutes
cronjob action=create \
  name="오늘의 다운로드 페이지 생성" \
  schedule="every 15m" \
  script="gen-today-page.py" \
  no_agent=true \
  deliver=local
```

## Pitfalls

- **Browser cache**: Old today.html may be cached. Add `Cache-Control: no-cache` in Caddy header or use a unique filename per day.
- **Large file lists**: 100+ files → page is ~50KB. Acceptable. For 1000+ files, consider pagination.
- **Symlink output**: If the same page should appear at multiple URLs (e.g., `domain1.com/today` and `domain2.com/puter`), symlink the output file to both locations.
- **Midnight rollover**: When the date changes, the page will show 0 files until new files arrive. This is correct behavior — yesterday's list naturally disappears.
