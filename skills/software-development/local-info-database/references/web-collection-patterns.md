# Web Data Collection Patterns for Local Info Databases

## When web_extract Is Unavailable

If the configured search backend (e.g., DuckDuckGo) doesn't support URL extraction, use the browser tool chain as a fallback:

```python
# Step 1: Navigate to the page
browser_navigate(url="https://example.com/article")

# Step 2: Extract full text content via JavaScript
# (Better than browser_snapshot for long articles — avoids truncation)
browser_console(expression="document.body.innerText")

# Step 3: For scrollable long pages, get segments
browser_console(expression="document.body.innerText.substring(0, 10000)")
browser_scroll(direction="down")
browser_console(expression="document.body.innerText.substring(8000, 15000)")
```

**Performance note:** Browser sessions are slow (~5-10s per navigation). Group all same-site navigations together. Use `web_search` first to find the best candidates, then only browse the top 2-3 pages.

### Targeted Heading Extraction (Preferred for Blog-Like Articles)

For articles that list places in a numbered/bulleted format — travel blogs, restaurant roundups, "top 10" lists — full body text extraction wastes time parsing ads, menus, navigation, and affiliate links. Instead, extract only the headings:

```javascript
// Extract all h2, h3, h4 headings — these typically contain place names
browser_console(expression="Array.from(document.querySelectorAll('h2, h3, h4')).map(h => h.textContent.trim()).join('\\n')")
```

**Example output from a "15 Danang Cafes" blog:**
```
HOTELS
TOURS
1. Cà Phê Muối Huế
Ca Phe Muoi Hue
2. Nam House
NAM House
3. Nối Café
Noi Cafe
...
```

**Why this is better:**
- **Instant:** Returns in < 1 second — no scrolling, no segments, no parsing through 50KB of text
- **Clean:** No ads, navigation text, affiliate links, or cookie consent noise
- **Self-describing:** Numbered headings directly give you the name, rank, and category
- **Deterministic:** Same input always produces the same output — no truncation or lazy-load issues

**When NOT to use heading extraction:**
- If the article puts place names in regular `<p>` or `<li>` elements rather than headings
- If you also need addresses, phone numbers, or descriptions from the same page (use full text for that)
- If headings are generic ("The Best Coffee Shops", "Where to Eat") rather than specific names

**Fallback — element-type-agnostic extraction:**
If the blog uses `<strong>` or `<li>` for names instead of headings, try:
```javascript
// Extract all list items (covers numbered restaurant lists)
browser_console(expression="Array.from(document.querySelectorAll('li')).map(li => li.textContent.trim()).filter(t => t.length > 5 && t.length < 200).join('\\n')")
```

### Segmented Extraction for Long Articles

Some article pages are very long (50+ paragraphs of restaurant reviews). The browser snapshot truncates at ~8K chars, so you need to extract in segments:

```python
# Step 1: Navigate and get first segment
browser_navigate(url)
text1 = browser_console(expression="document.body.innerText.substring(0, 15000)")
# → Returns first ~15K chars

# Step 2: Scroll to trigger lazy-loading and get next segment
browser_scroll(direction="down")
text2 = browser_console(expression="document.body.innerText.substring(15000, 30000)")
# → Returns next ~15K chars

# Step 3: Continue until you reach the end or hit article boundaries
browser_scroll(direction="down")
text3 = browser_console(expression="document.body.innerText.substring(30000, 45000)")
```

**Pattern for parsing segmented output:** Scan each segment for:
1. **Numbered/bulleted lists** of place names (e.g., "1. Bún Chả Trường Thọ")
2. **Headings in ALL CAPS** or bold markers (e.g., "### Lighthouse", "Eco Green Cafe & Bistro")
3. **Address blocks** following a place name (look for "Address: Google Maps" or "위치:")
4. **Korean restaurant names** in a long English article — they'll typically be in `Hangul` characters

After collecting place names from all segments, deduplicate in Python before checking the DB.

### Performance Budget for Browser-Based Extraction

Each browser operation takes 5-15 seconds:
- `browser_navigate`: ~5-10s (slowest — spins up the browser session)
- `browser_console`: ~1-2s per expression
- `browser_scroll`: ~1-2s per scroll

**Typical budget for a 15-30 place collection:**
| Phase | Time | Tool Calls |
|-------|------|-----------|
| Web search (5-6 queries) | ~10s | 5-6 |
| Browse 2-3 promising results | ~30s | 3 navigations + 3 console reads |
| DB dedup checks (15 candidates) | ~10s | 15 terminal calls |
| Batch insert | ~2s | 1 terminal call |
| **Total** | **~60s** | **~25-30 calls** |

Optimize by **doing one thorough browser read** of the best article rather than 3 quick reads that each miss half the content. A single well-chosen blog post often yields 10-15 new places in one pass.

## Multi-Page Data Gathering Strategy

When gathering data from scratch, navigate to 2-3 different pages in sequence to cover different categories:

```python
# Launch multiple browser navigations in sequence
# (browser can only do one page at a time)
pages = [
    "https://article-with-restaurants.com/",
    "https://cafe-guide.com/",
    "https://nightlife-guide.com/",
]

all_new_places = {}

for url in pages[:2]:  # Pick best 2 to limit time
    browser_navigate(url)
    full_text = browser_console("document.body.innerText")
    # Extract place names...
    
# Heavy pages (cookie walls, popups) should be skipped — 
# click "Accept all cookies" first if needed
```

**Performance budget:** Each browser session (navigate + console read) takes ~10-15 seconds. For a collection of 50 new places across 20 candidates, budget 3-5 minutes for browsing, 30 seconds for DB checks, and 10 seconds for inserts.

## Korean-Language Search Strategy

English searches yield generic travel guides. Korean searches unlock detailed local content:

| Search Query | Target Content | Typical Sources |
|---|---|---|
| `"다낭 맛집 추천 2026"` | Restaurants & food | Korean blog posts, Naver blogs |
| `"다낭 카페 베스트"` | Cafes | Korean travel blogs |
| `"다낭 관광지 명소"` | Tourist spots | Korean travel guides |
| `"다낭 밤문화 클럽 바"` | Nightlife | Korean nightlife guides |
| `"다낭 마사지 스파 추천"` | Massage/spa | Korean spa review sites |
| `"Da Nang best restaurants 2026"` | English reviews (fewer hits but wider coverage) | TripAdvisor, blogs |

**Korean search tip:** Add `2026` or current year to get fresh results. Korean blogs often post yearly-updated lists (e.g., "다낭 맛집 추천 2026 최신판").

**Search strategy cascade:**
1. Start with the 5-6 Korean queries from the table above (these find the richest content)
2. Scan result snippets for blog articles with numbered lists (ideal for heading extraction)
3. Only fall back to English queries if Korean results are sparse
4. For nightlife/massage categories, Korean-language sources (like `dananghere.com`, `kdanolza.com`) are vastly more detailed than English sources

## Curl Fallback When Browser Also Fails

Some Korean WordPress sites deploy aggressive bot-blocking (NinjaFirewall, Cloudflare, etc.) that blocks both `web_extract` AND the Hermes browser tool. When that happens, try raw `curl` with a desktop User-Agent:

```bash
curl -sL --max-time 15 \
  -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36" \
  "https://example.com/article/"
```

**Limitations of raw curl vs browser:**
- JavaScript-rendered content is invisible — you get the initial HTML only
- Image-heavy pages won't lazy-load images
- Wix/React sites serve their full JS shell, not plain content
- Best for: WordPress blog posts, static markdown pages, simple HTML articles
- Avoid for: SPA-heavy sites (Wix, React SPAs, sites with paywalls)

**When to try curl (in order):**
1. Korean WordPress travel blogs — usually render all content server-side
2. Naver Blog posts — sometimes work with the right User-Agent
3. TripAdvisor pages — work reliably with curl (table-based layout)
4. Static sites (no login wall)

**When NOT to try curl (use browser or skip):**
1. Wix sites (like `vieteran.net`) — the entire content is JS-rendered
2. Sites showing CAPTCHA or DDoS-protection pages
3. Sites that redirect to a login page

**Pattern: cascade through fallbacks**

```python
# Step 1: Try web_extract (fastest, cheapest)
# Step 2: If fails, try browser (handles JS, but slowest)
# Step 3: If browser also fails (403/DDoS protection), try curl
# Step 4: If curl fails, skip the URL and try the next candidate
```

**Performance note:** Each curl call takes ~2-15 seconds depending on page size. This is faster than the browser (~10-15s per navigation) but yields less content. Use it only when the browser fails.

## SQL File Pattern for Safe Multi-Line Inserts

When inserting many records with special characters (Korean/Vietnamese diacritics, phone numbers with `&` or `+`, apostrophes in names), shell heredocs can fail because:

1. The Hermes terminal tool detects `&` in the command text and blocks foreground execution with: `"Foreground command uses '&' backgrounding"`
2. Single quotes inside Korean/Vietnamese names clash with SQL quoting
3. Long heredocs with 10+ INSERT statements are fragile

**Fix: Write SQL to a temp file first, then execute it.**

```python
# Step 1: Write all INSERT statements to a .sql file
from hermes_tools import write_file

sql_content = "".join([
    f"INSERT INTO places (category, name_ko, name_en, address) "
    f"VALUES ('{cat}', '{ko}', '{en}', '{addr}');\n"
    for cat, ko, en, addr in new_places
])

write_file(path="/tmp/insert_places.sql", content=sql_content)

# Step 2: Execute the file
from hermes_tools import terminal
terminal("cd /path && sqlite3 danang_info.db < /tmp/insert_places.sql")

# Step 3: Clean up
terminal("rm /tmp/insert_places.sql")
```

**Why this works:**
- No `&` characters in the shell command (only `sqlite3 db.db < file.sql`)
- Single quotes are handled by SQLite's own parser, not the shell
- The file can be previewed before execution (just `read_file` it)
- No risk of the terminal tool misinterpreting command content

**When to use SQL file vs terminal vs execute_code:**
| Scenario | Pattern | Reason |
|----------|---------|--------|
| < 5 records, simple ASCII data | `terminal()` with inline SQL | Fastest for small batches |
| 5-50 records, with special chars | **SQL file + `terminal(...'< file.sql')`** | Avoids shell escaping hell |
| > 50 records | SQL file + terminal with `.import` | Best performance |
| **Cron job context** | **SQL file + `terminal(...'< file.sql')`** | `execute_code` is **BLOCKED** in cron mode |

### ⚠️ CRITICAL: execute_code Is BLOCKED in Cron Jobs

When running as a cron job (the Hermes session that spawned this task runs as a background job), **`execute_code` will be rejected** with:

```
BLOCKED: execute_code runs arbitrary local Python (including subprocess calls that bypass shell-string approval checks). Cron jobs run without a user present to approve it.
```

This means all the `execute_code`-based patterns (Python sqlite3, executemany, f-string SQL generation) **cannot be used** in cron context. Instead:

**✅ Cron-safe patterns (use these):**

1. **Terminal-based SQLite with proper escaping:**
```bash
sqlite3 db.db "INSERT INTO places (name_ko) VALUES ('name with '' quote');"
```

2. **SQL file for batch inserts** (recommended for 5+ records):
```sql
-- /tmp/insert.sql
INSERT INTO places (category, name_ko, district, created_at, updated_at)
VALUES ('cafe', 'Place Name', 'Hai Chau', datetime('now'), datetime('now'));
```
Then: `sqlite3 db.db < /tmp/insert.sql`

3. **Shell heredoc with BEGIN TRANSACTION** (safe if no special chars):
```bash
sqlite3 db.db << 'EOSQL'
BEGIN TRANSACTION;
INSERT INTO places (name_ko) VALUES ('Place 1');
INSERT INTO places (name_ko) VALUES ('Place 2');
COMMIT;
EOSQL
```
⚠️ Single quotes in heredocs: In Korean/Vietnamese names with apostrophes (e.g., `분짜 꾸옌 하우스 (Bun Cha Quyen's House)`), double the quote: `Quyen''s`

## Terminal-Based SQLite for Cron Jobs

When running SQLite operations in a cron job context (no Python sqlite3 module needed, execute_code blocked):

```python
from hermes_tools import terminal

# Schema check
result = terminal("cd /path/to/db && sqlite3 mydb.db '.schema'")

# Count query
result = terminal("cd /path/to/db && sqlite3 mydb.db 'SELECT COUNT(*) FROM places'")

# Search query with LIKE (handle shell quoting in Python)
keyword = "some place"
# SAFE: use Python f-strings with single-quote escaping
sql = f"SELECT id, name_ko FROM places WHERE name_ko LIKE '%{keyword.replace(chr(39), chr(39)+chr(39))}%'"
result = terminal(f"cd /path/db && sqlite3 db.db \\\"{sql}\\\"")

# Insert (escape single quotes in values)
name = "Place with O'Brien in name"
name_safe = name.replace("'", "''")
result = terminal(f"sqlite3 db.db \"INSERT INTO places (name_ko) VALUES ('{name_safe}')\"")
```

**Critical: Shell quoting gotchas**

- **Apostrophes in names**: `피자 4P's 다낭` breaks shell quoting. Always escape `'` → `''` for SQLite, but also ensure the outer shell quoting is consistent.
- **Prefix with `cd /path/db &&`** — the terminal default working directory may not be the DB directory
- **Use `-header -column` for readable output**: `sqlite3 -header -column db.db "SELECT * FROM places LIMIT 5"`
- **For cron jobs, always use char(39) escaping in Python** when injecting user-supplied strings into SQL:
  ```python
  # SAFE pattern for terminal commands with user-supplied strings
  safe_value = value.replace("'", "''")
  terminal(f"sqlite3 db.db \"SELECT id FROM places WHERE name_ko = '{safe_value}'\"")
  ```

## Batch Insert Pattern

For adding many places at once via cron-safe terminal:

```python
from hermes_tools import terminal
import datetime

now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

places = [
    ("restaurant", "목식당", "Moc Seafood", "Korean description", "태그1,태그2"),
    ("cafe", "골렘 커피", "Golem Coffee Shop", "Korean description", "태그3,태그4"),
]

for cat, name_ko, name_en, desc, tags in places:
    # Escape single quotes
    ko_safe = name_ko.replace("'", "''")
    en_safe = name_en.replace("'", "''")
    desc_safe = desc.replace("'", "''")
    tags_safe = tags.replace("'", "''")
    
    sql = f"""INSERT INTO places (category, name_ko, name_en, description_ko, tags, created_at, updated_at)
VALUES ('{cat}', '{ko_safe}', '{en_safe}', '{desc_safe}', '{tags_safe}', '{now}', '{now}');"""
    
    result = terminal(f"cd /path/db && sqlite3 db.db \"{sql}\"")
```

**For cron jobs, prefer this approach over `execute_code`:**
- Wrap in `BEGIN TRANSACTION ... COMMIT` for faster multi-record inserts
- Use a .sql file (see SQL File Pattern above) for 10+ records to avoid command-line length limits
- For 20+ records, batch into a single terminal call with heredoc:
  ```python
  sql_content = "BEGIN TRANSACTION;\n"
  for cat, name_ko, ... in places:
      sql_content += f"INSERT INTO places (...) VALUES ('{cat}', '{name_ko.replace(chr(39), chr(39)+chr(39))}', ...);\n"
  sql_content += "COMMIT;"
  terminal(f"cd /path/db && sqlite3 db.db '{sql_content}'")
  ```

**Note on performance:** Individual INSERTs are slow for large batches. 20+ inserts in a transaction take ~0.5s total vs ~10s individually. Always batch.

## Complete Cron Job Pattern

Skeleton for a data-collection cron job:

```
1. web_search() with Korean keywords (5-6 parallel searches)
2. For each promising result URL:
   a. browser_navigate(url)
   b. Try heading extraction first: browser_console("Array.from(document.querySelectorAll('h2,h3,h4')).map(...)")
   c. If headings are generic (not place names), fall back to full body text
   d. Extract place names from the output
3. For each candidate place:
   a. terminal("sqlite3 ... SELECT id FROM places WHERE name_ko = 'X'")
   b. If NOT found, add to insert list
4. Batch INSERT all new places (in transaction)
5. Report: "X new places added: [names]"
6. If 0 new: output [SILENT]
```

**Dedup verification:** Always verify with a secondary check — small differences in Korean naming (e.g., "썬트라 야시장" vs "손짜 야시장") won't match a simple LIKE query. Check both `name_ko` and `name_en` with partial matches.

### ⚠️ Cron-Specific Blockers

Beyond `execute_code` being blocked, cron jobs have these extra constraints:

| Tool/Feature | Available in Cron? | Notes |
|---|---|---|
| `web_search` | ✅ Yes | Works normally |
| `terminal()` | ✅ Yes | Foreground only |
| `browser_*` | ✅ Yes | Works but slow (~10s/nav) |
| `web_extract` | ✅ Yes | Unless backend is ddgs (search-only) |
| `execute_code` | ❌ **BLOCKED** | No workaround — use terminal() |
| `write_file` | ✅ Yes | Use for .sql file creation |
| `read_file` | ✅ Yes | Use for checking DB export |
| `session_search` | ✅ Yes | Works normally |
| `clarify` (asking user questions) | ❌ Not allowed | No user present — make decisions autonomously |
| `delegate_task` | ✅ Yes | Can spawn subagents in parallel |

**Decision rule:** Whenever you'd naturally reach for `execute_code` in an interactive session (Python sqlite3, f-string SQL generation, data processing between tool calls), **convert it to terminal-based operations** in cron mode. Pre-create SQL files with `write_file` for complex inserts.
