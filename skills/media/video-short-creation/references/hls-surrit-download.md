# HLS Segment Download from surrit.com CDN

> Generic technique for downloading HLS video from surrit.com (used by missav.ws as its video CDN).
> Segments are served as `.jpeg` files (TS-in-disguise) to evade crawlers.

## Prerequisites

```bash
pip install curl_cffi  # Required — must impersonate Chrome to bypass CDN
```

## Pipeline

### Step 1: Get UUID from page HTML

The surrit.com UUID is embedded in the missav.ws video page as a pipe-delimited string inside a `<script>` or inline JS context.

**Regex pattern:**
```
\|([a-f0-9]+)\|([a-f0-9]+)\|([a-f0-9]+)\|([a-f0-9]+)\|([a-f0-9]+)\|com\|surrit
```

**UUID construction (swap segments):**
```python
uuid = f"{m.group(5)}-{m.group(4)}-{m.group(3)}-{m.group(2)}-{m.group(1)}"
```

**Fallback pattern** (if above misses):
```python
uuid = re.search(r'surrit\.com/([a-f0-9-]+)', page_html).group(1)
```

### Step 2: Get playlist.m3u8

```
GET https://surrit.com/{uuid}/playlist.m3u8
Referer: https://missav.ws/en/{video_code}
```

Returns a multivariant playlist:
```m3u8
#EXTM3U
#EXT-X-STREAM-INF:BANDWIDTH=1416800,RESOLUTION=640x360
360p/video.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=2514600,RESOLUTION=854x480
480p/video.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=4606800,RESOLUTION=1280x720
720p/video.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=8115800,RESOLUTION=1920x1080
1080p/video.m3u8
```

Select the quality you want by matching `RESOLUTION=1280x720` for 720p.

### Step 3: Get segment playlist

```
GET https://surrit.com/{uuid}/{quality_dir}/video.m3u8
```

Where `{quality_dir}` is like `720p/`, `1080p/`, etc.

Returns the segment list:
```m3u8
#EXTM3U
#EXT-X-TARGETDURATION:10
#EXTINF:6.000,
video0.jpeg
#EXTINF:6.000,
video1.jpeg
...
```

### Step 4: Download segments

Segments are served as `.jpeg` files but contain MPEG-TS data (anti-crawler disguise):

```
GET https://surrit.com/{uuid}/{quality_dir}/video{N}.jpeg
```

**Key points:**
- Each segment URL: `{base_url}{quality_dir}/video{s}.jpeg` where `s` is the 0-indexed segment number
- Required header: `Referer: https://missav.ws/...`
- Must use `impersonate='chrome'` in curl_cffi
- Only count segments with `status_code == 200` AND `len(content) > 1000` (valid)
- Typical segment duration: ~6 seconds, size: ~800KB-1.2MB

### Step 5: Concatenate segments

Simple binary concatenation works (TS format):

```python
with open(output_path, 'wb') as out:
    for part_file in sorted(part_files):
        with open(part_file, 'rb') as f:
            out.write(f.read())
```

### Step 6: Extract 3-minute highlight

Pick a middle portion of the video (avoid intro/credits):

```python
seg_count = min(total_segments, SHORT_DURATION // 6)  # 180s / 6s per seg = 30 segs
start_seg = max(0, (total_segments - seg_count) // 2)  # middle portion
```

## Complete Python implementation

```python
def download_video(code, url):
    ref = json.dumps(url)

    # Step 1: Get UUID
    r = requests.get(url, impersonate='chrome', timeout=15)
    m = re.search(r"\|([a-f0-9]+)\|([a-f0-9]+)\|([a-f0-9]+)\|([a-f0-9]+)\|([a-f0-9]+)\|com\|surrit", r.text)
    uuid = f"{m.group(5)}-{m.group(4)}-{m.group(3)}-{m.group(2)}-{m.group(1)}"

    # Step 2: Get playlist
    sess = requests.Session()
    pl = sess.get(f"https://surrit.com/{uuid}/playlist.m3u8",
                  impersonate='chrome', headers={"Referer": url})

    # Step 3: Find 720p stream
    target = "720p/video.m3u8"  # or parse from playlist
    base = f"https://surrit.com/{uuid}/"

    # Step 4: Get segment names
    seg_resp = sess.get(base + target, impersonate='chrome', headers={"Referer": url})
    segs = [l for l in seg_resp.text.strip().split('\n')
            if l.strip() and not l.strip().startswith('#')]

    # Step 5: Download middle portion
    SHORT_DURATION = 180
    seg_count = min(len(segs), SHORT_DURATION // 6)
    start_seg = max(0, (len(segs) - seg_count) // 2)

    for s in range(start_seg, start_seg + seg_count):
        s_url = f"{base}720p/video{s}.jpeg"
        sr = sess.get(s_url, impersonate='chrome', headers={"Referer": url}, timeout=30)
        if sr.status_code == 200 and len(sr.content) > 1000:
            with open(f"part_{s:05d}.ts", 'wb') as f:
                f.write(sr.content)
```

## Pitfalls

- **curl_cffi required**: Standard `requests` doesn't support `impersonate` — surrit.com returns 403 without proper TLS fingerprint
- **.jpeg != JPEG**: The `.jpeg` extension is a disguise; files contain MPEG-TS data. Just binary-concatenate them.
- **Base URL doesn't include quality dir**: `base` is `https://surrit.com/{uuid}/`, segments are at `{base}{quality_dir}/video{N}.jpeg`
- **Referer header mandatory**: Without it, CDN returns 403
- **Segment count mismatch**: The segment playlist may list more segments than actually available (404 on late segments). Always check HTTP status and content length.
- **Quality directory**: Parsed from the variant m3u8 line, e.g. `720p/video.m3u8` → `os.path.dirname("720p/video.m3u8")` → `"720p"`
