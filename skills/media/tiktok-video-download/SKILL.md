---
name: tiktok-video-download
category: media
tags: [tiktok, video-download, short-video, api]
description: Download TikTok videos from a server using tikwm.com API (works when yt-dlp TikTok extractor is broken). Covers search + download workflow.
---

# TikTok Video Download

Download TikTok (and other short-form) videos when yt-dlp's official TikTok extractor is broken due to API changes. Uses the third-party [tikwm.com](https://www.tikwm.com) API as a working fallback.

## When to use

- `yt-dlp` reports `"The program functionality for this site has been marked as broken"` for TikTok
- Need to download TikTok videos without a logged-in session or cookies
- Batch downloading trending/hashtag content from TikTok

## Workflow

### 1. Search for TikTok videos (single term)

```python
import requests

url = "https://www.tikwm.com/api/feed/search"
headers = {"User-Agent": "Mozilla/5.0"}
params = {"keywords": "kpop", "count": 30, "cursor": 0}

resp = requests.post(url, data=params, headers=headers, timeout=15)
data = resp.json()

if data.get("code") == 0:
    videos = data.get("data", {}).get("videos", [])
    for v in videos:
        video_id = v.get("video_id")
        views = v.get("play_count", 0) or v.get("view_count", 0) or 0
        author = v.get("author", {}).get("nickname", "?")
        likes = v.get("digg_count", 0)
        print(f"ID: {video_id} | Views: {views:,} | ♥ {likes}")
```

### 2. Discovering High-View Content (Multi-Term Strategy)

Tikwm's search API has no "sort by views" option. To find the most viral content, use **multi-term search + dedup + sort**:

```python
terms = ["kpop", "bts", "blackpink", "newjeans", "twice", "aespa",
         "ive tiktok", "kpop dance", "kpop viral", "kpop most viewed"]

all_videos = {}
for term in terms:
    resp = requests.post(api, data={"keywords": term, "count": 30}, headers=headers, timeout=15)
    data = resp.json()
    if data.get("code") == 0:
        for v in data.get("data", {}).get("videos", []):
            vid = v.get("video_id", "")
            if vid and vid not in all_videos:
                views = v.get("play_count", 0) or v.get("view_count", 0) or 0
                all_videos[vid] = {"video_id": vid, "views": views, ...}
    time.sleep(0.15)  # rate limit

# Sort by views descending
sorted_videos = sorted(all_videos.values(), key=lambda x: x["views"], reverse=True)
top_100 = sorted_videos[:100]  # pick the highest-view
```

**Results:** Searching 20-40 K-pop terms yields 3000+ unique videos, with top videos reaching 50-158M views. Distribution is roughly: 2-3 at 100M+, 5-10 at 50M+, 100+ at 10M+.

### 3. Download a video by ID

```python
dl_resp = requests.post(
    "https://www.tikwm.com/api/",
    data={"url": f"https://www.tiktok.com/@kpop/video/{video_id}", "hd": 1},
    headers=headers,
    timeout=15
)
dl_data = dl_resp.json()

if dl_data.get("code") == 0:
    # Prefer no-watermark (play), fall back to wmplay
    video_url = dl_data.get("data", {}).get("play", "") or dl_data.get("data", {}).get("wmplay", "")
```

### 3. Save to file

```python
video_resp = requests.get(video_url, headers=headers, timeout=60)
with open(f"kpop_{video_id}.mp4", "wb") as f:
    f.write(video_resp.content)
```

## API Details

| Endpoint | Method | Params | Returns |
|----------|--------|--------|---------|
| `https://www.tikwm.com/api/feed/search` | POST | `keywords`, `count` (max ~30), `cursor` | Video list with IDs, author info, engagement stats |
| `https://www.tikwm.com/api/` | POST | `url` (TikTok video URL), `hd` (0/1) | Download links in `data.play` (no watermark) and `data.wmplay` (with watermark) |

## Cross-Server Download (SSH)

When downloading to a **remote server** (e.g., 110 server) rather than locally:

```python
# 1. Copy the download script to the remote server
scp download_tiktok.py root@<REMOTE_IP>:/root/

# 2. Run remotely via SSH
ssh root@<REMOTE_IP> "python3 /root/download_tiktok.py"

# 3. Or write the script inline to the remote server, then execute
ssh root@<REMOTE_IP> 'python3 -c "import requests, json, os; ..."'
```

**SSH key setup for remote access:**
```bash
# Copy SSH key (requires password once)
sshpass -p '<password>' ssh-copy-id -o StrictHostKeyChecking=no root@<REMOTE_IP>

# Subsequent connections use key auth (no password needed)
ssh -o StrictHostKeyChecking=no root@<REMOTE_IP> "command"
```

## Metadata Sidecar Files

When bulk-downloading for a feed/app integration, save a `.meta` file alongside each video to preserve view counts, author, and other data that would otherwise be lost after the download:

```python
meta = {
    "video_id": video_id,
    "title": title[:80],
    "author": author,
    "views": views,
    "likes": likes,
}
with open(f"{filepath}.meta", "w") as f:
    json.dump(meta, f)

# Later, reconstruct the feed from .meta files:
for f in os.listdir(video_dir):
    if f.endswith(".meta"):
        with open(os.path.join(video_dir, f)) as mf:
            meta = json.load(mf)
        # Reconstruct video dict with metadata
```

## Pitfalls

- **Rate limiting**: tikwm.com may throttle if you send too many requests quickly. Add delays (0.2-0.5s) between downloads. For batch of 100+, add randomized delays (0.3-0.5s) and expect 10-15 minutes total.
- **Watermark**: `play` (no watermark) is preferred but sometimes unavailable. Always fall back to `wmplay`.
- **Video quality**: Setting `hd=1` requests higher resolution but may fail for some videos. Retry with `hd=0` if empty.
- **No search for specific users**: The search endpoint searches by keyword/hashtag, not by username. For user-specific downloads, use the user's profile URL with the download endpoint.
- **Server file system**: Save files to a designated downloads directory (e.g. `/root/loops/tiktok/`). Don't pollute the project root.
- **SSH heredoc quoting**: When writing multi-line Python scripts inside SSH commands, use proper quoting to avoid shell interpolation of `$`, backticks, and `${}`. Write the script to a temp file first via `scp`, then execute it.
- **View distribution (K-pop TikTok)**: Searching ~20 K-pop terms via multi-term dedup yields roughly: 2-3 videos at 100M+ views, 5-10 at 50M+, 100+ at 10M+, 200+ at 5M+, 500+ at 1M+. The tikwm API does NOT have access to every 100M+ video; use multi-term search as a discovery workaround.

## Serving Downloaded Videos as a Feed API

After downloading TikTok videos, you can serve them as a JSON feed for a Flutter (or any) app via a lightweight HTTP API. This avoids needing to insert videos into a database.

### How it works

1. Videos are stored in a directory (e.g., `/root/loops/storage/app/public/tiktok/`)
2. Each video has an optional `.meta` sidecar file with metadata (title, views, likes, author)
3. A simple Python HTTP server reads the directory, constructs JSON in `LoopVideo.fromJson` format, and serves it at `/loops/feed`
4. The videos themselves are served by the existing web server (nginx, loops-app, etc.)

### Quick start

```bash
# 1. Start the feed API server (port 8767)
python3 scripts/tiktok-feed-api.py &

# 2. Test the feed
curl -s http://localhost:8767/loops/feed | head -c 500

# 3. Point your Flutter app's LoopsService to this URL
# In loops_service.dart:
#   final String _baseUrl = 'http://<SERVER_IP>:8767';
```

### Video URL format

The API returns `video_url` as `https://<SERVER_IP>:<SERVER_PORT>/storage/app/public/tiktok/<filename>`. The `SERVER_PORT` is the port of your existing web server that serves static files (e.g., 8080 for loops-app nginx).

### Regenerating missing metadata

If `.meta` files were not saved during download, regenerate them by looking up each video ID via the tikwm.com API:

```bash
# On the server hosting the videos:
python3 -c "
import requests, json, os, time
video_dir = '/root/loops/storage/app/public/tiktok'
api = 'https://www.tikwm.com/api/'
headers = {'User-Agent': 'Mozilla/5.0'}
for f in os.listdir(video_dir):
    if not f.endswith('.mp4') or os.path.exists(f + '.meta'):
        continue
    vid = f.replace('tiktok_', '').replace('.mp4', '')
    resp = requests.post(api, data={'url': f'https://www.tiktok.com/@k/video/{vid}'}, headers=headers, timeout=15)
    data = resp.json()
    if data.get('code') == 0:
        info = data.get('data', {})
        with open(f + '.meta', 'w') as mf:
            json.dump({'video_id': vid, 'title': (info.get('title','') or '')[:80],
                       'views': info.get('play_count',0) or info.get('view_count',0) or 0,
                       'likes': info.get('digg_count',0) or 0,
                       'author': info.get('author',{}).get('nickname','?')}, mf)
    time.sleep(0.3)
"
```

This is rate-limited to ~3 requests/second to avoid triggering tikwm.com throttling.

## Related

- Reference file: `references/tikwm-api.md` — API response structure and field descriptions
- Script file: `scripts/download-tiktok.py` — full search + download script with single-term mode, batch multi-term discovery (top-N by views), metadata sidecar file saving, skip-if-exists resume, and remote SSH deployment support.
- Script file: `scripts/tiktok-feed-api.py` — lightweight REST API that serves downloaded videos as a JSON feed consumable by Flutter/mobile apps (LoopVideo.fromJson format).
