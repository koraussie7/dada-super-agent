# USADISK Auto-Downloader — API, Browser Fallback & OTT Pipeline

USADISK (usadisk.com) is a Korean webhard service for K-drama/K-movie/downloadable broadcasting content. This reference documents:

1. The **GraphQL API** (broken as of May 2026 — returns `member: null`)
2. **Browser automation fallback** via Playwright + `old.usadisk.com` (working)
3. **JAR reverse-engineering** — how to extract API endpoints from `usadiskDownloaderV2.2.0.jar`
4. 720p quality filtering via file resolution field
5. Full OTT ingestion pipeline with Dailymotion external URL registration (bypasses upload limits)
6. Multi-server architecture (225 temporary → 110 future with 10TB)
7. Cron-based automation (1-minute check cycle)

> **⚠️ API Status (May 2026):** The GraphQL API at `api1.usadisk.com/graphql` is broken.
> - Login endpoint (`/auth/login`) returns no response
> - Token validation returns `member: null` even with valid tokens
> - `content.usadisk.com` CDN DNS does not resolve
> - **Fallback:** `old.usadisk.com` website (HTTP 200) with Playwright automation
> - **New platform:** `tv.usadisk.com` (Next.js SPA) — old login redirects here but doesn't authenticate

---

## API Architecture

| Component | URL | Status |
|-----------|-----|--------|
| GraphQL API | `https://api1.usadisk.com/graphql` | ❌ Broken (member: null) |
| REST API base | `https://api1.usadisk.com` | ❌ Broken |
| New Web (Next.js SPA) | `https://tv.usadisk.com` | ✅ Online but auth required separately |
| Old Web (PHP/redirect) | `https://old.usadisk.com` | ✅ HTTP 200 — login form POSTs to tv.usadisk.com |
| Contents CDN | `https://content.usadisk.com` | ❌ DNS not resolving |
| Desktop app (Electron) | `usadisk-destop/1.5.2` | ✅ JAR decompiled below |

## GraphQL API (Discovered from Apollo Client Cache + JAR Decompilation)

The USADISK frontend uses Apollo Client. Dump `window.__APOLLO_CLIENT__.cache.extract()` in browser devtools to discover queries and response shapes. Additionally, `usadiskDownloaderV2.2.0.jar` contains the full API client implementation.

### Key Query: `GetEpisodes` (Full auth-only version from JAR)

```graphql
query GetEpisodes($tvContentId: ID, $channel: ID, $keyword: String,
                  $fromDate: String, $toDate: String, $offset: Int,
                  $limit: Int, $orderBy: String, $direction: String,
                  $search: Boolean) {
  episodes(
    tvContentId: $tvContentId
    channel: $channel
    keyword: $keyword
    fromDate: $fromDate
    toDate: $toDate
    offset: $offset
    limit: $limit
    orderBy: $orderBy
    direction: $direction
    search: $search
  ) {
    data {
      index: id
      title
      episodeNumber
      isAdult
      releasedAt
      createdAt
      tvContent { title __typename }
      files {
        data {
          index: id
          resolution          # 1080/720/450/360
          storageVolumeId
          fileHash
          name
          packet
          runtime             # seconds
          __typename
        }
        __typename
      }
      __typename
    }
    __typename
  }
}
```

### Mutation: `PurchaseItem` (returns download URL)

```graphql
mutation PurchaseItem($memberId: ID, $fileId: ID, $contentType: String,
                      $skipPurchase: Boolean, $clientVersion: String) {
  purchaseItem(memberId: $memberId, fileId: $fileId, contentType: $contentType,
               skipPurchase: $skipPurchase, clientVersion: $clientVersion) {
    url         # ← Download URL
    code
    message
    __typename
  }
}
```

### Mutation: `AddClientOpenLogs` (telemetry, non-critical)

```graphql
mutation AddClientOpenLogs($memberId: ID, $type: String, $fileIds: [ID],
                           $episodeId: ID, $movieContentId: ID, $clubPostId: ID) {
  addClientOpenLogs(memberId: $memberId, type: $type, fileIds: $fileIds,
                    episodeId: $episodeId, movieContentId: $movieContentId,
                    clubPostId: $clubPostId) { id __typename }
}
```

### Direct API Call (curl) — likely broken

```bash
curl -s 'https://api1.usadisk.com/graphql' \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer YOUR_TOKEN' \
  -d '{"operationName":"GetEpisodes","variables":{"keyword":"#드라마","limit":5},"query":"..."}'
```

## REST Endpoints (Broken — No Response)

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/auth/login` | POST | Login — returns no response (May 2026) |
| `/contents/getClientUrl` | POST | Get download URL |
| `/contents/checkNeedPurchase` | POST | Check if purchase needed |

## Browser Automation Fallback (Playwright + old.usadisk.com)

When the API is down, `old.usadisk.com` (legacy PHP site) still works. The JAR's `BrowserUsaDiskContentProvider` + `BrowserAutomation` classes implement this via Playwright.

### Key Endpoints

| URL | Purpose |
|-----|---------|
| `https://old.usadisk.com/t_search.php?file_only=1&adult=1&s_mode=1&s_type=title&s_val={keyword}&s_select=fileshare&t_search_code={code}&list_scale=200` | Search content |
| `https://old.usadisk.com/webDown/index.php?pg_mode=view&code={code}&idx={idx}` | View episode download page |
| `https://old.usadisk.com/webDown/file.php` | Download file |
| `https://{host}/file2.php?fileidx={fileidx}&code={code}&link_idx={link_idx}&size={size}&title={title}&clubid={clubid}` | CDN download URL pattern |

### Login Detection (XPath)

```xpath
// Check if logged in:
//a[contains(@href,'login/index.php?pg_mode=out')]

// Click to open login:
//a[contains(@href,'loginSendit')]
```

### Login Flow (old.usadisk.com → tv.usadisk.com)

The legacy site login form (`document.login_form`) submits to the **new Next.js platform** — not back to itself:

```javascript
function loginSendit(f) {
    if(!chkBlank(f.userid,"아이디를 입력해주세요.")) return;
    else if (!chkBlank(f.userpw,"패스워드를 입력해주세요.")) return;
    f.action = "https://tv.usadisk.com";  // ← submits to new platform
    f.submit();
}
```

The login trigger link:
```html
<a href="javascript:loginSendit(document.login_form);" tabindex="3">
  <img src="/template/intro/images/login_bg_btn.gif" border="0">
</a>
```

After submission, the browser redirects to `tv.usadisk.com` which is a **Next.js SPA**. Check auth status by inspecting `window.__NEXT_DATA__`:

```javascript
// In browser devtools or Playwright:
const nextData = JSON.parse(
  document.getElementById('__NEXT_DATA__').textContent
);
// → { props: { pageProps: { isLoggedIn: false } } }
```

**Known issue (May 2026):** The old-site credentials (`kooz`/`1234`) produce `isLoggedIn: false` on `tv.usadisk.com`. A new account registration or password reset on the new platform is needed.

The old site page source also contains a redirect script and session key:

```javascript
let id = "";
const sessionKey = "f1acd431ec05e00104a5a315b053643c";
function moveToNewSite() {
  let url = "https://www.usadisk.com"
  // ...
}
```

Cookies set by the old site include a `_path` cookie pointing to `tv.usadisk.com`, confirming the redirect flow.

### Pitfall: Headless Login with Playwright

- The `loginSendit()` function is inside an HTML comment (`<!-- ... -->`) on the main page, wrapped in a <script> tag. Playwright evaluates it fine, but be aware the source looks like a comment to casual inspection.
- The `onkeydown="loginInputSend(document.login_form)"` on the password field submits on Enter key — useful for headless automation:
  ```python
  page.fill('input[name=userpw]', 'password')
  page.keyboard.press('Enter')
  ```
- The form expects `userid` and `userpw` field names (not `username`/`password`).

### Playwright Configuration

```python
# Launch args from JAR:
args = [
    "--no-sandbox",
    "--disable-setuid-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--disable-blink-features=AutomationControlled",
]
# User-Agent (from JAR ApiUsaDiskContentProvider)
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
              "AppleWebKit/537.36 Chrome/140.0.0.0 Safari/537.36")
DOWNLOAD_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
               "AppleWebKit/537.36 usadisk-destop/1.5.2 "
               "Chrome/108.0.5359.62 Electron/22.0.0 Safari/537.36")
```

## JAR Reverse-Engineering Technique

When `usadiskDownloaderV2.2.0.jar` is available (199MB ZIP → 208MB JAR), extract the API:

```bash
# 1. Extract JAR from ZIP
mkdir -p /opt/usadisk-downloader && cd /opt/usadisk-downloader
unzip /path/to/usadiskDownloaderV2.2.0.zip
# → usadiskDownloader.jar (208MB, Java 23 class version 67.0)

# 2. Install Java 23 (Temurin)
wget -qO- https://packages.adoptium.net/artifactory/api/gpg/key/public | gpg --dearmor \
  -o /usr/share/keyrings/adoptium.gpg
echo "deb [signed-by=/usr/share/keyrings/adoptium.gpg] \
  https://packages.adoptium.net/artifactory/deb \
  $(awk -F= '/VERSION_CODENAME/{print$2}' /etc/os-release) main" \
  > /etc/apt/sources.list.d/adoptium.list
apt-get update -qq && apt-get install -y temurin-23-jre

# 3. Decompile key classes
cd /opt/usadisk-downloader
unzip -p usadiskDownloader.jar org/dmel01/ApiUsaDiskContentProvider.class > /tmp/class

# 4. Extract string constants (URLs, GraphQL queries, etc.)
javap -verbose -p /tmp/class | grep -oP 'String \K.*'
# → Reveals: https://api1.usadisk.com/graphql, GraphQL queries, mutations

# 5. Extract method bytecode
javap -c -p /tmp/class
# → Reveals full method logic including API call flow

# 6. Extract BrowserAutomation (Playwright)
for cls in BrowserUsaDiskContentProvider BrowserAutomation; do
  unzip -p usadiskDownloader.jar org/dmel01/$cls.class > /tmp/$cls.class
  strings /tmp/$cls.class | grep -E "https?://"
done
```

### Key classes in the JAR

| Class | Purpose |
|-------|---------|
| `ApiUsaDiskContentProvider` | GraphQL API client (broken) |
| `BrowserUsaDiskContentProvider` | Playwright-based old.usadisk.com automation (working) |
| `BrowserAutomation` | Playwright browser launch, login, navigation |
| `VideoDownloaderWithGUI` | Main Swing GUI (headless-incompatible) |
| `ConfigManager` | Category config (News=US_NS, Drama=US_DR, Entertainment=US_SH, CurrentEvents=US_SI) |
| `DownloadUploadProcessor` | DM/PeerTube upload pipeline |
| `PeerTubeAuth` / `DailyMotionAuth` | Platform auth |
| `ProgressLogger` / `DownloadLogger` | Logging |

## CLI Tools

### 1. Playwright-Based Browser Downloader (`usadisk-browser-dl.py`)

Installed at `/usr/local/bin/usadisk-browser-dl.py`. Uses Playwright to automate `old.usadisk.com`.

```bash
# Login (saves cookies to ~/.usadisk_cookies.json)
usadisk-browser-dl.py login --username kooz --password YOUR_PW

# Search content
usadisk-browser-dl.py search "런닝맨"
usadisk-browser-dl.py search "드라마" --download  # auto-download

# View episode page
usadisk-browser-dl.py view "https://old.usadisk.com/webDown/index.php?pg_mode=view&code=..."

# Direct download
usadisk-browser-dl.py download "javascript:directDownload(...)"

# Interactive browser session (visible)
usadisk-browser-dl.py --visible shell
```

### 2. GraphQL API Downloader (`usadisk-dl.py`)

Installed at `/usr/local/bin/usadisk-dl.py`. Uses the GraphQL API. Broken since May 2026.

```bash
usadisk-dl.py login --username kooz --password YOUR_PW
usadisk-dl.py search --keyword "런닝맨" --category entertainment
usadisk-dl.py download --file-id 123456
usadisk-dl.py validate
```

### Legacy Tool (`/root/usadisk_dl.py`)

Uses the REST API (`/auth/login`, `/contents/getClientUrl`). Currently broken.

```bash
python3 /root/usadisk_dl.py login --id USER --pw PASS
python3 /root/usadisk_dl.py trending
python3 /root/usadisk_dl.py search "드라마명"
python3 /root/usadisk_dl.py download --id "KBS1.프로그램-41"
```

## CLI Search Usage (Working — May 2026)

The CLI tool at `/usr/local/bin/usadisk-api-dl.py` supports several search modes:

### Basic Search

```bash
# Search by keyword (all categories)
usadisk-api-dl.py search "드라마명"

# Search by category
usadisk-api-dl.py search --channel 드라마 --limit 5 --quality 720p --info

# Full output with file IDs
usadisk-api-dl.py search "키워드" --info
# Returns: 프로그램명-회차      Ep.N    timestamp
#          Files: 1080p(ID:xxx), 720p(ID:yyy), ...
```

### Date-Range Search

Filter episodes by their release date. Useful for finding yesterday's or today's content:

```bash
# Find drama episodes from yesterday
usadisk-api-dl.py search --channel 드라마 --from-date 2026-05-29 --to-date 2026-05-29 --quality 720p --info --limit 100

# Find variety episodes from this week
usadisk-api-dl.py search --channel 예능 --from-date 2026-05-25 --to-date 2026-05-29 --quality 720p --info

# All categories from today
for cat in 드라마 예능 뉴스 시사교양 웹드라마; do
    usadisk-api-dl.py search --channel "$cat" --from-date "$(date +%F)" --to-date "$(date +%F)" --quality 720p --info
done
```

**Note:** USADISK may not have daily updates. When `--from-date --to-date` returns "No episodes found", try expanding the date range or checking the most recent episodes without date filters:

```bash
# Fallback: get the most recent 50 episodes
usadisk-api-dl.py search --channel 드라마 --limit 50 --quality 720p --info
# Then manually check timestamps against yesterday's range
```

### Auto-Download

```bash
# Search + download in one command
usadisk-api-dl.py search "드라마명" --download /path/to/output/

# Search by category and download 720p
usadisk-api-dl.py search --channel 드라마 --limit 10 --quality 720p --download ~/usadisk_downloads/
```

## Categories (from ConfigManager in JAR)

| Name | Code | Quality Options |
|------|------|-----------------|
| News 뉴스 | `US_NS` | 360p, 450p, 720p, 1080p |
| Drama 드라마 | `US_DR` | 360p, 450p, 720p, 1080p |
| Entertainment 예능 | `US_SH` | 360p, 450p, 720p, 1080p |
| Current Events 시사 교양 | `US_SI` | 360p, 450p, 720p, 1080p |

## Session / Cookie Files

| File | Content |
|------|---------|
| `~/.usadisk_session.json` | Legacy REST API session (`member.id`, `member.token`) |
| `~/.usadisk_cookies.json` | Browser cookies (Playwright persistent auth) |
| `TokenUsaDiskAPI.json` | GraphQL API token (`token`, `memberId`) |

## Pipeline: USADISK → Dailymotion

`/root/ott-project/pipeline_usadisk.py` runs every 1 minute via Hermes cron job.

### Flow

```
[1분 cron] → GraphQL check 5 categories (드라마,예능,뉴스,시사교양,웹드라마)
           → filter 720p+ (resolution >= 720)
           → download to local video dir
           → register with DM via external URL (NO upload limit!)
           → record in DB (dailymotion_videos table)
           → cleanup files older than 24h
```

### Dailymotion External URL Registration

Key insight: DM's `POST /me/videos` accepts a `url` field pointing to an externally hosted video. This **completely bypasses upload limits** (no file upload to DM servers).

```python
data = {
    "url": f"https://ontvkorea.com/videos/{filename}",
    "title": "Program Name (category)",
    "channel": "tv",  # or "news", "entertainment"
    "published": True,
    "is_created_for_kids": False,
}
requests.post("https://api.dailymotion.com/me/videos",
    headers={"Authorization": f"Bearer {token}"}, json=data)
```

### Two Modes

| Mode | Flag | Server | Video Dir | DM URL |
|------|------|--------|-----------|--------|
| **225-local** (temporary) | `--local` | 185.55.243.225 | `/data/videos/` (1TB HDD, 955GB free) | `https://ontvkorea.com/videos/` |
| **110-remote** (future) | (default) | 185.55.240.110 | `/var/www/videos/` (10TB planned) | `http://185.55.240.110:8082/videos/` |

### 225-Local Mode Details

225 server (185.55.243.225):
- 1TB HDD at `/data/` (955GB free)
- Caddy serves ontvkorea.com with `/videos/*` static file handler
- Caddy config: `handle_path /videos/* { root * /data/videos file_server }`
- Cron: `cd /root/ott-project && venv/bin/python3 pipeline_usadisk.py --cron --local`
- DB: `/root/ott-project/data/ott.db`
- State: `/root/ott-project/data/processed_episodes.json`
- Dailymotion API keys in `/root/ott-project/.env`
- No SCP needed — files saved directly to `/data/videos/`

### State Tracking

State stored in `processed_episodes.json`. Each processed episode records:
- `episode_id`: "KBS1.기쁜우리좋은날-41" (unique identifier)
- `program`, `category`, `dm_id`, `status` (discovered/registered/error)
- Stats: total_discovered, total_downloaded, total_registered, total_errors

### Cron Job

Created via `cronjob` tool as a no_agent script:

```python
script = "cd /root/ott-project && source venv/bin/activate && python3 pipeline_usadisk.py --cron --local 2>&1"
# schedule: every 1m, deliver: origin
```

Status check: `python3 /root/ott-project/pipeline_usadisk.py --status`

## Capacity (100 files/day, ~1hr each)

- ~80 GB/day download + ~80 GB/day DM egress
- 225 server: 955GB free → ~12 days retention
- 110 server (future 10TB): ~2-3 months retention
- State dedup prevents re-processing

## Pitfalls

- **Download URLs are temporary/signed** — download immediately after getting URL
- **DM processes external URLs async** — don't delete source file immediately (wait ~24h)
- **DM needs access to your server IP** — Caddy on ontvkorea.com works for public domains
- **ffprobe for duration** — `ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 file.mp4`
- **File size minimum 50MB** — below that is likely low quality or corrupt
- **Skipped episodes stay in state** — use `--force` to reprocess
- **GraphQL returns max 30 per category** — pagination via `offset` parameter
- **웹드라마 often has 0 results** — not all categories have content at all times

## Dailymotion API Setup

```
DM_CLIENT_ID=218c6f92adb957144f34
DM_CLIENT_SECRET=e1f6924c62a84c25b3a9eae8f7b5da781595b71a
Scope: manage_videos (for upload/external URL registration)
Endpoint: https://api.dailymotion.com
```
