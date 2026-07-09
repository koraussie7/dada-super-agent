# YouTube Metadata Extraction — oEmbed Fallback

## Problem
yt-dlp often can't download from this server because YouTube CDN blocks the IP range. The android extractor (`--extractor-args "youtube:player_client=android"`) works but is slow and unreliable (stalls at 36%, 71%).

## Solution: YouTube oEmbed API
No API key needed. Returns metadata reliably even when yt-dlp is fully blocked.

```python
import urllib.request, json

def get_yt_metadata(video_id):
    """Get video title + channel from oEmbed (no API key)."""
    url = f"https://www.youtube.com/oembed?url=https://youtube.com/watch?v={video_id}&format=json"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read())
            return {
                'title': data.get('title', '?'),
                'channel': data.get('author_name', '?'),
                'thumbnail': data.get('thumbnail_url', ''),
                'type': data.get('type', 'video'),
            }
    except Exception as e:
        return {'error': str(e)}
```

## What oEmbed Provides
- `title` — video title
- `author_name` — channel name
- `author_url` — channel URL
- `thumbnail_url` — thumbnail image
- `type` — "video"
- `html` — embed HTML

## What oEmbed Does NOT Provide
- View count
- Duration
- Upload date
- Description

For view counts, fall back to web search (e.g., search "VIDEO_ID site:youtube.com million views").

## Combined Pattern
```python
# 1. Try oEmbed for title + channel (reliable)
meta = get_yt_metadata(video_id)
title = meta.get('title', video_id)

# 2. Try yt-dlp for view count (unreliable but worth trying)
try:
    info = subprocess.run(
        ["yt-dlp", "--print", "view_count", 
         f"https://youtube.com/watch?v={video_id}"],
        capture_output=True, text=True, timeout=10
    )
    views = info.stdout.strip()
except:
    views = "N/A"

# 3. Fall back to web search for view count
if views == "N/A":
    search = f"\"{video_id}\" \"million views\" \"election fraud\""
    # web_search(query=search)
```
