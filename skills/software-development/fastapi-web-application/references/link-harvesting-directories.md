# Link Harvesting from Korean Directories

This reference covers the repeated pattern of scraping link data from Korean link-collection sites (주소랜드, jusogo.markets, 주소모아, etc.) and bulk-inserting into a FastAPI + SQLite app.

## Common Link Directory Sites

| Site | URL | Structure |
|------|-----|-----------|
| 주소랜드 | `jusoland1.com` | Table with site name + external URL. Category pages at `/List/카테고리명` |
| 주소모아 | `jusogo.markets` | Image-banner ads + category pages. External links in `<a>` tags |
| 주소모음 | `wepplication.github.io/links/` | `<dl><dt>` term + `<dd><a>` link pairs in `<h2>`-delimited sections |
| 토렌트 순위 | `jaewook.net/archives/2613` | HTML `<table>` with torrent name + URL columns |

## Technique 1: curl + Regex (Static HTML)

Best for pages without JS rendering. Fast, cheap, works on most Korean directories.

```bash
python3 << 'PYEOF'
import urllib.request, re, html

req = urllib.request.Request("https://www.jusoland1.com/",
    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"})
raw = urllib.request.urlopen(req, timeout=15).read().decode('utf-8', errors='replace')

# Extract all external links with text
links = []
for m in re.finditer(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', raw, re.S):
    href = html.unescape(m.group(1))
    text = re.sub(r'<[^>]+>', '', m.group(2)).strip()
    text = html.unescape(text)
    if 'source-domain.com' not in href and href.startswith('http'):
        links.append((text, href))

# Deduplicate by URL
seen = set()
for text, href in links:
    if href not in seen:
        seen.add(href)
        print(f"  {text:25s} → {href}")
PYEOF
```

### Pattern: Section Extraction from `<h2>`-delimited Pages

For sites like `wepplication.github.io/links/` where content is split by `<h2>` headings:

```python
sections = {}
for m in re.finditer(r'<h2[^>]*>([^<]+)</h2>(.*?)(?=<h2|$)', raw, re.S):
    section_name = m.group(1).strip()
    section_html = m.group(2)
    items = re.findall(r'<a href="([^"]+)"[^>]*>([^<]+)</a>', section_html)
    sections[section_name] = items  # [(text, url), ...]
```

## Technique 2: browser_console + querySelectorAll (JS-rendered Pages)

Best for pages that render tables or dynamic content via JavaScript.

```javascript
// In browser_console:
JSON.stringify([...document.querySelectorAll('table tbody tr')].map(row => {
    const cells = [...row.querySelectorAll('td')];
    if (cells.length >= 3) {
        return {
            no: cells[0]?.textContent?.trim(),
            name: cells[1]?.textContent?.trim(),
            link: cells[2]?.querySelector('a')?.href || cells[2]?.textContent?.trim()
        };
    }
    return null;
}).filter(x => x !== null && x.name))
```

### When to Use Which

| Page Type | Tool | Why |
|-----------|------|-----|
| Plain HTML with `<a>` tags | curl + regex | Fast, no browser overhead |
| Tables with `<td>` cells | browser_console | JS may transform DOM after load |
| Image banners (no alt text) | browser (get_images) | Alt text in images carries names |
| Pages behind bot protection | browser (stealth mode) | Browser has fingerprint evasion |

## Deduplication

Korean link directories heavily overlap. Always use `INSERT OR IGNORE`:

```sql
INSERT OR IGNORE INTO links (category, name, url, description, tags, is_featured)
VALUES ('19금 🔞', '밍키넷', 'https://mingky04.live/', '성인사이트', '성인,19금', 0);
```

## Category Sub-Organization

When inserting links from a directory that has sub-categories, use the description field or tags to preserve the original grouping:

```python
# From wepplication.github.io, preserve the original section as description
("포털 사이트", "aagag.com", "https://aagag.com/mirror/", "커뮤니티 모아보기")
("정보 사이트", "hogangnono.com", "https://hogangnono.com/", "아파트 실거래 비교")
```

## Single-Character Site Names (jusogo.markets)

Many Korean directory sites use single Korean characters as image alt text for link names. These are typically:
- **오** → 오피, 오피사이트
- **건** → 건마 (gunma, massage)
- **모** → 모두, 모두오피
- **마** → 마사지
- **야** → 야마, 야동
- **대** → 대밤 (daegu night)
- **부** → 부산, 부산달리기

Map these to full names by checking the URL pattern or the image file path when possible.

## Pitfalls

1. **wget fails on adult sites** — Many Korean adult/op sites block direct server access (403). Use the browser tool or proxy for these.
2. **Redirect tracking** — Some directories use intermediate redirect pages (`/go.php?id=X`). Follow the redirect chain to get the final URL.
3. **Punycode domains** — Many casino sites use `xn--` punycode domains. The browser tool flags them as security warnings — acknowledge to proceed.
4. **Image-only banners** — Links without text content are common. Extract site names from `<img alt="">` attributes or adjacent text nodes.
5. **URL freshness** — Korean link directories often have stale URLs. Verify with `curl -s -o /dev/null -w "%{http_code}"` before inserting.
