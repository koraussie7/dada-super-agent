# tvmon1.com Bulk Import — Scraping 37K+ Video Entries

When sourcing content from a TVMon-style (티비몬) listing site into a local `_index.json` for an OTT media site, use this pattern.

## Architecture

```python
# Per-category, paginated scraping:
# Listing page (30 items/page)  →  extract title/link/thumbnail  →  append to category list
# All categories combined  →  _index.json  (7.5MB for 37K entries)
# No video page HTML download needed — embed URLs are encrypted (Bunny CDN tokens)
```

## Actual Scale (ontvkorea.com, May 2026)

| Category | Pages | Items |
|----------|:----:|:-----:|
| movie (영화) | 763 | 15,602 |
| world (해외드라마) | 432 | 7,380 |
| animation (일반 애니) | 255 | 4,920 |
| kor_movie (한국영화) | 139 | 2,448 |
| old_ent (추억의 예능) | 95 | 1,590 |
| old_drama (추억의 드라마) | 71 | 1,110 |
| sisa (시사/다큐) | 59 | 1,042 |
| ent (예능) | 61 | 1,110 |
| ani_movie (극장판 애니) | 47 | 870 |
| ott_ent (해외 예능) | 45 | 750 |
| drama (드라마) | 24 | 510 |
| **Total** | **~1,991** | **37,332** |

## Key Patterns

### 1. Thread-Safe HTTP Sessions (v4 — Working)

**❗ CRITICAL:** Never share a single `requests.Session()` across threads in `ThreadPoolExecutor`. Sessions are NOT thread-safe — concurrent usage silently corrupts cookies, headers, and connection pooling, causing ~50%+ empty page returns.

**Working approach (v4):** Create a fresh `requests.Session()` inside each `scrape_page()` call:

```python
def scrape_page(args):
    """Scrape one page — each call creates its own session (thread-safe)"""
    cat, page = args
    s = requests.Session()
    s.headers.update(HEADERS)
    try:
        time.sleep(0.3)  # per-request delay
        r = s.get(f"https://tvmon1.com/{cat}?&sst=subidx&page={page}", timeout=30)
        if r.status_code != 200:
            return []
        # ... parse logic
    except:
        return []
```

**DO NOT use** `threading.local`, worker initializers, or shared session pools — the simplest approach (new session per call) is also the most reliable.

### 2. Rate Limiting

The source site handles ~10 concurrent req/s before returning empty pages. Safe configuration:

```python
with ThreadPoolExecutor(max_workers=3) as ex:
    futures = {ex.submit(scrape_page, (cat, p)): p for p in range(1, max_p + 1)}
    for f in as_completed(futures):
        entries = f.result()
        ...
        time.sleep(0.08)  # per-completion delay
```

- **3 concurrent workers** + **80ms delay** = polite ~12 req/s sustained
- Avoid >5 workers even with delay — source may rate-limit connections
- Some pages return 200 with 0 items (out-of-range page numbers in paginator). These are NOT rate limits — just empty pages. Log them separately as "empty" not "failed"

### 3. HTML Parsing Pattern (TVMon Listing Page)

TVMon-style pages use this HTML structure per item:

```html
<li style="position:relative;">
    <a href="https://tvmon1.com/movie/31175/406735390" class="img">
        <img src="/data/peakl/thumb/xxx.webp" alt="" ...>
        <div class="overlay"></div>
        <span class="good">...</span>
    </a>
    <a href="https://tvmon1.com/movie/31175/406735390" class="title">Title</a>
</li>
```

Extract with:

```python
blocks = re.findall(r'<li[^>]*style="position:relative;">(.*?)</li>', html, re.DOTALL)
for b in blocks:
    link_m = re.search(r'href="(https://tvmon1\.com/[^"]+/\d+/\d+)"', b)
    img_m = re.search(r'src="([^"]+)"', b)
    title_m = re.search(r'class="title"[^>]*>(.*?)</a>', b, re.DOTALL)
```

Each block has exactly 30 items per page. Both the image link `<a class="img">` and title link `<a class="title">` are inside the `<li>` block.

### 4. Pagination URL Format

```python
url = f"https://tvmon1.com/{cat}?&sst=subidx&page={page}"
```

The leading `?&` is intentional (the PHP backend appends params to a base URL that may already have a query string). Works for all categories.

Get max page count:

```python
def get_page_count(cat):
    r = requests.get(f"https://tvmon1.com/{cat}", timeout=20)
    pages = re.findall(r'page=(\d+)', r.text)
    return max([int(p) for p in pages]) if pages else 0
```

Not all page numbers in the range have content. ~50% of pages may return 0 items (out-of-range entries in the paginator component). This is normal.

### 5. Output Format

```python
{
  "title": "Title",
  "link": "https://tvmon1.com/movie/31175/406735390",
  "thumbnail": "https://tvmon1.com/data/peakl/thumb/xxx.webp"
}
```

### 6. No Video Page Downloads

Individual video pages on tvmon1.com use **encrypted tokens** (`data-session1` attribute with SHA-like `src`/`p` hashes). The actual embed URL (Bunny CDN) is loaded via JavaScript from these tokens. You CANNOT extract raw video URLs.

**Strategy:** Keep links pointing to `tvmon1.com` for actual video playback. Your site acts as a listing/index layer only. The Caddy config proxies the Dailymotion embed/CDN for any self-hosted content.

## Progress Monitoring

For 2,000+ pages, run as a background process and log to a file:

```python
LOG = "/path/to/scrape.log"
def log(msg):
    with open(LOG, "a") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {msg}\n")
    print(msg, flush=True)

# In main loop:
if done % 30 == 0:
    log(f"  {done}/{max_p} pages ({len(cat_entries)} items, {empty} empty)")
```

## Running

```bash
# Via PM2 or terminal background
cd /path/ott-project && python3 scrape_tvmon.py
```

Background via terminal with notification:
```python
terminal("cd /path && python3 scrape_tvmon.py", background=True, notify_on_complete=True)
```

## Finding Recently Updated Episodes

TVMON episode pages contain a registration date that can be parsed from cached HTML without visiting each page:

```bash
# Search all cached drama episode pages for registration dates
for f in $(find /root/DADA-AI/ontvkorea/tvmon1.com/drama -name '*.html'); do
    d=$(grep -oP '등록된 날짜[^<]*' "$f")
    [ -n "$d" ] && echo "$f: $d"
done
# Output example:
# ./3969/406735441.html: 등록된 날짜 : 2026.05.29
# ./3773/406735311.html: 등록된 날짜 : 2026.05.28
```

The registration date text follows the pattern `등록된 날짜 : YYYY.MM.DD` in the page HTML, inside a `<li>` after the heading. This works for any cached episode page regardless of category (drama, movie, ent, etc.).

For the **live site** (non-cached), scrape episode pages directly:

```bash
curl -s "https://tvmon1.com/drama/3969/406735441" -H "User-Agent: Mozilla/5.0" \
  | grep -oP '등록된 날짜[^<]*'
# 등록된 날짜 : 2026.05.29
```

### TVMON Site Structure: Drama Series vs Individual Episodes

TVMON's drama listing page (`/drama?&sst=subidx&page=1`) shows **drama series** (e.g., "로맨스의 절댓값", "멋진 신세계"), not individual episodes. Clicking a series leads to its detail page which lists all episodes with their registration dates.

Key observations:
- Each drama series URL: `https://tvmon1.com/drama/{series_id}/{episode_id}` — the page shows a SINGLE episode with its video player and episode navigation
- The sidebar shows all episodes of that series (e.g., 1화 through 16화)
- New episode registration = the page was recently added/updated
- Only ~12 individual drama episode pages are cached locally at any time (selective scraping)

## Pitfalls

1. **Shared session across threads** — This is the #1 cause of scraper failure. A shared `requests.Session()` in `ThreadPoolExecutor` causes ~50% of pages to return 0 items due to silent cookie/header corruption. Symptoms: `done` counter progresses normally but item count is 1-2/page instead of 30/page. Each `scrape_page()` call MUST create its own `requests.Session()`.

2. **Empty pages ≠ failure** — TVMon's paginator shows a fixed page range (e.g., 763 pages for movie) even though only ~300 have content. The remaining ~460 pages return 200 with 0 items. Expected empty rate: ~40-50%. Log "empty" separately from "failed".

3. **Video embed URLs are encrypted** — Don't try to scrape video pages for raw URLs. The Bunny CDN tokens (`data-session1` with SHA-like `src`/`p` hashes) require JavaScript execution to decrypt. Keep tvmon1.com as the video source.

4. **JSON output size** — 37K+ entries produces a `_index.json` of ~7.5MB. Fine for static serving but may cause slow client-side rendering. Consider pagination or lazy loading.

5. **Rebranding after import** — `sed -i 's/tvmon/ontv/g'` changes JSON links from `tvmon1.com` to `ontv1.com` which breaks video playback. Either revert JSON links back to `tvmon1.com` or proxy the source domain.

6. **Caddy `tls internal` for public domains** — Running `tls internal` instead of `tls admin@domain.com` on a Cloudflare-proxied domain generates self-signed certs that browsers reject. Always use `tls admin@email.com` for Let's Encrypt auto-cert on public-facing domains.
