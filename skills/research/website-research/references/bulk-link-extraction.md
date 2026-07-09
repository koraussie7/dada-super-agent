# Bulk Link Extraction from Source Directory Sites

Extract ALL external links from a source directory/링크모음 site and import them into a link collection database (SQLite). Used when the user asks to "extract all addresses from site X and insert into category Y."

## When to Use

User provides a URL (usually a Korean 링크모음/주소모음 site) and asks to import all its links into a specific category in a FastAPI+SQLite link directory.

## Workflow

### 1. Quick Health Check

First check if the source site is reachable:

```bash
curl -sI "https://source-site.com" | head -5
dig +short source-site.com
```

### 2. Browser Reconnaissance (visual structure)

Navigate to understand the site structure:

```python
browser_navigate(url=source_url)
browser_snapshot()
```

Look for:
- Category sections (성인사이트, 오피/밤문화, 무료웹툰, etc.)
- "더보기 >" links that lead to full category pages
- Numbered lists of sites (🥇, 🥈, 🥉 ...)
- Status indicators (접속가능 / 접속불가능)
- Table structures vs description lists (dl/dt/dd) vs flat link lists
- Image-based site names (alt text on `<img>` tags)

### 3. Click for Full Category Pages

Click "더보기" links to load full category pages, then navigate to them directly:

```python
browser_click(ref="@e18")  # "성인사이트 더보기 >"
# Then extract the URL
browser_console(expression="document.location.href")
```

### 4. Extraction Strategy Selection

Choose the extraction strategy based on the site's HTML structure. Try strategies in this order:

#### Strategy A: Browser Console Table Extraction (fastest, most reliable)

For sites that use HTML `<table>` with `<tbody>` / `<tr>`:

```javascript
// Run in browser_console to get all table rows
JSON.stringify([...document.querySelectorAll('table tbody tr')].map(row => {
    const cells = [...row.querySelectorAll('td')];
    if (cells.length >= 3) {
        const no = cells[0]?.textContent?.trim();
        const name = cells[1]?.textContent?.trim();
        const link = cells[2]?.querySelector('a')?.href || cells[2]?.textContent?.trim();
        return { no, name, link };
    }
    return null;
}).filter(x => x !== null && x.name));

// For multiple tables, iterate:
JSON.stringify([...document.querySelectorAll('table')].map((t, i) => {
    const rows = [...t.querySelectorAll('tbody tr')].map(row => {
        const cells = [...row.querySelectorAll('td')];
        if (cells.length >= 3) {
            const name = cells[1]?.textContent?.trim();
            const link = cells[2]?.querySelector('a')?.href || cells[2]?.textContent?.trim();
            return { name, link };
        }
        return null;
    }).filter(x => x !== null);
    const heading = t.closest('section')?.querySelector('h3')?.textContent || `Table ${i+1}`;
    return { heading, rows, count: rows.length };
}))
```

**Best for:** Torrent site rankings, price comparison tables, any structured tabular data.

#### Strategy B: HTML Source Extraction via curl + regex

For sites with flat `<a>` links, description lists, or simple structures:

```python
import urllib.request, ssl, re, html

ssl_ctx = ssl.create_default_context()
ssl_ctx.check_hostname = False
ssl_ctx.verify_mode = ssl.CERT_NONE

req = urllib.request.Request(
    "https://source-site.com/category-page",
    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
)
raw = urllib.request.urlopen(req, context=ssl_ctx, timeout=15).read().decode('utf-8', errors='replace')

links = []
for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', raw, re.I | re.S):
    href = m.group(1)
    text = re.sub(r'<[^>]+>', '', m.group(2)).strip()
    text = html.unescape(text)
    if href.startswith('http') and 'source-site' not in href:
        if not any(s in href for s in ['google.com','naver.com','daum.net']):
            links.append((text, href))
```

Note: Use `python3 << 'PYEOF' ... PYEOF` heredoc to avoid shell escaping issues.

#### Strategy C: Description List (dl/dt/dd) Parsing

For sites that use `<dl>` with category terms and definition links (e.g., wepplication.github.io/links):

```python
# Split by h2 sections first, then parse each dl block
for m_section in re.finditer(r'<h2[^>]*>([^<]+)</h2>(.*?)(?=<h2|$)', raw, re.S):
    section_name = m_section.group(1).strip()
    section_html = m_section.group(2)
    items = []
    for a in re.finditer(r'<dd><a href="([^"]+)"[^>]*>([^<]+)</a>', section_html):
        href = html.unescape(a.group(1))
        text = a.group(2).strip()
        items.append((text, href))
```

**Pattern:** `<h2>카테고리명</h2><dl><dt>항목설명<dd><a href="...">name</a>...`

#### Strategy D: Numbered Links + Image Alt Text Matching

When the page shows numbered links (text="1", "2", "3") with site names only in image alt attributes:

```python
# Step 1: Get all image alt texts
browser_get_images()
# alt="밍키넷", alt="야동코리아", alt="AV19" ...

# Step 2: Extract numbered link URLs with curl
raw = urllib.request.urlopen(req).read().decode()
numbered_links = []
for m in re.finditer(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(\d+)</a>', raw):
    numbered_links.append((m.group(2), m.group(1)))

# Step 3: Extract site names from image alt texts
image_names = []
for m in re.finditer(r'alt="([^"]+)"', raw):
    name = m.group(1).strip()
    if name and not name in ['', ' ', '접속불가']:
        image_names.append(name)

# Step 4: Match by position
for i, (no, url) in enumerate(numbered_links):
    name = image_names[i] if i < len(image_names) else f"Site {no}"
    print(f"  {name} → {url}")
```

### 5. Verify Key URLs

Spot-check critical URLs work:

```bash
curl -s -o /dev/null -w "%{http_code}" "https://example-site.com" --connect-timeout 5
```

Note: Many adult/torrent sites return 403 from server IPs — this doesn't mean the link is dead, just that it blocks server access.

### 6. Deduplication

Before inserting, deduplicate by URL to handle sites where multiple names map to the same destination:

```python
seen = set()
unique = []
for text, href in all_links:
    if href not in seen:
        seen.add(href)
        unique.append((text, href))
```

### 7. SQLite Batch Insert

Insert all extracted links into the database in a single transaction:

```bash
sqlite3 /path/to/database.db "
INSERT INTO links (category, name, url, description, tags, is_featured) VALUES
('19금 🔞', 'SiteName', 'https://site.com/', '설명', '태그', 0),
...;
"
```

### 8. Verify Import

```bash
sqlite3 /path/to/database.db "SELECT COUNT(*) FROM links;"
sqlite3 /path/to/database.db "SELECT COUNT(*), category FROM links GROUP BY category ORDER BY COUNT(*) DESC;"
```

## Pitfalls

- **Korean character encoding in URLs**: Category names with emoji (🔞) or Korean chars need URL encoding for curl. Use `python3 -c "import urllib.parse; print(urllib.parse.quote('19금 🔞'))"` to get the encoded form.
- **Site blocks server IPs**: Many adult/19+ Korean sites return 403/503 to server IPs. This doesn't indicate a dead link — users can still access them. Document accessibility issues in the description.
- **Browser DOM access limitations**: Some sites serve content via JavaScript that `curl` can't render. Use browser tools (`browser_snapshot`, `browser_vision`, `browser_get_images`) to extract data from JS-rendered sections.
- **Multi-page listings**: If the main page shows only top 10 and has "더보기 >" links, navigate to the full listing page and re-extract. The "더보기" link is often an anchor to a collapsed section, not a separate page. Click it and check if the URL changes.
- **Duplicate detection**: Before inserting, deduplicate by URL. Some sites serve as the target for multiple site names.
- **접속불가 (inaccessible) sites**: Some links are dead. Include them anyway but mark clearly — the user may want a complete catalog regardless of current status.
- **Domain rotation**: Torrent/adult sites frequently change subdomain numbers. The URL extracted today may be dead tomorrow.
- **No single extraction strategy works for all sites**: Sites use tables, description lists, flat `<a>` links, or JS-generated content. Try Strategy A (browser console table) first — it works for structured data. Fall back to B/C/D for less structured pages.
- **Avoid saving to memory**: The specific extracted links are session-level data. Save the extraction technique as a skill, not the extracted URLs.

## Related References

- `references/ipfs-privacy-proxy-system.md` — IPFS snapshot + proxy fallback privacy layer for link directories
