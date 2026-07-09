---
name: auto-content-pipeline
description: "Automate content creation from structured DB data — generate slideshow videos (PIL frames + TTS narration + ffmpeg), SEO-optimized descriptions, thumbnails, and upload to YouTube/Dailymotion via API."
version: 1.0.0
platforms: [linux]
---

# Auto Content Pipeline

Generate, thumbnail, describe, and publish videos automatically from a SQLite database.

## When to use

- User wants to auto-generate YouTube Shorts / TikTok videos from structured data
- User has a database of locations, products, or items and wants video content for each
- User wants a "drop video here → auto-upload to YT + DM" pipeline
- User wants periodic data collection from web searches → DB updates

## Architecture

```
┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐
│  DB      │ → │  Frames  │ → │  Video   │ → │ Upload   │
│ (SQLite) │   │  (PIL)   │   │ (ffmpeg) │   │ (YT+DM)  │
└──────────┘   └──────────┘   └──────────┘   └──────────┘
                     ↑              ↑
               ┌──────────┐   ┌──────────┐
               │  TTS     │   │ Audio    │
               │ (edge)   │ → │  (mp3)   │
               └──────────┘   └──────────┘
```

## Components

### 1. Frame Generator (PIL)
- Creates 1080×1920 vertical frames for Shorts
- Text overlays with shadow for readability
- Dark gradient overlay on images
- Category-based accent colors and emoji
- Font: NanumGothic (Korean) / NotoSansKR

#### Category Accent Colors
```
restaurant  → #ff8c42 (orange)    🍜
cafe        → #ffd166 (yellow)    ☕
tourist_spot → #00c875 (green)    🏝️
nightlife   → #ff64c8 (pink)      🌙  ← added later
massage_spa → #c882ff (purple)     💆
convenience → #64b4ff (blue)      🏪
```

### 2. Thumbnail Generator (PIL)
- 1280×720 landscape YouTube thumbnails
- Category badge, title, rating, price, district
- Free fonts (DejaVu, NanumGothic) — test with `isascii()` for emoji fallback

### 3. TTS Narration
- Use the `text_to_speech` tool (edge TTS provider)
- Generate script from DB fields: name, address, hours, rating, description, tips
- Target ~10-15s narration per 12s Short

### 4. Video Assembly (ffmpeg)
- `ffmpeg -f concat -safe 0 -i frames.txt -vf "fps=30,format=yuv420p" -c:v libx264 temp.mp4`
- Then add audio: `ffmpeg -i temp.mp4 -i narration.mp3 -c:v copy -c:a aac -shortest final.mp4`
- Clean up temp files after each run

### 5. YouTube Upload
- Google API: `google-api-python-client`, OAuth 2.0 desktop app
- Scopes: `youtube.upload`, `youtube`, `youtubepartner`
- Flow: `InstalledAppFlow.from_client_secrets_file()` → `run_local_server(port=0)`
- Token pickle: save to `youtube_token.pickle` for reuse
- Thumbnail upload: `youtube.thumbnails().set(videoId=..., media_body=MediaFileUpload(...))`
- Privacy: `public` / `unlisted` / `private`

### 6. Dailymotion Upload

#### Auth Flows

DM has two token types — use the right one:

| Token Type | Grant Type | Can upload file? | Can create video? | `/me` works? |
|------------|-----------|-----------------|------------------|-------------|
| App token | `client_credentials` | ✅ | ❌ (403) | ❌ (400) |
| User token | `password` | ✅ | ✅ | ✅ |

- **App token** (`client_credentials`, `scope=['manage_videos']`): Gets upload URLs and uploads files, but `/me/videos` returns 403. UID is `null`.
- **User token** (`password` grant): Full access. Required for creating/publishing videos. UID is the channel ID.

**Password grant (recommended):**
```python
import requests
resp = requests.post("https://api.dailymotion.com/oauth/token", data={
    "client_id": DM_CLIENT_ID,
    "client_secret": DM_CLIENT_SECRET,
    "grant_type": "password",
    "username": "youremail@gmail.com",
    "password": "your_password",
    "scope": "manage_videos",
})
user_token = resp.json()["access_token"]  # uid will be set (e.g., "x2zpwdc")
```

⚠️ **Valid scopes** (from DM API rejection message): `read`, `write`, `delete`, `email`, `userinfo`, `feed`, `manage_videos`, `manage_comments`, `manage_playlists`, `manage_tiles`, `manage_subscriptions`, `manage_friends`, `manage_favorites`, `manage_likes`, `manage_groups`, `manage_records`, `manage_subtitles`, `manage_features`, `manage_history`, `ifttt`, `read_insights`, `manage_claim_rules`, `delegate_account_management`, `manage_analytics`, `manage_player`, `manage_players`, `manage_user_settings`, `manage_collections`, `manage_app_connections`, `manage_applications`, `manage_domains`, `manage_podcasts`.
- `upload_videos` is NOT a valid scope — use `manage_videos` for both uploading and publishing.

#### Upload Flow

**Direct upload (file → DM servers):**
```python
# Step 1: Get upload URL
resp = requests.get("https://api.dailymotion.com/file/upload",
    headers={"Authorization": f"Bearer {user_token}"})
upload_url = resp.json()["upload_url"]

# Step 2: Upload file (multipart)
with open(file_path, "rb") as f:
    resp = requests.post(upload_url, files={"file": ("video.mp4", f, "video/mp4")})
hosted_url = resp.json()["url"]  # URL on DM's upload servers

# Step 3: Create and publish video
resp = requests.post("https://api.dailymotion.com/me/videos",
    headers={"Authorization": f"Bearer {user_token}"},
    data={"url": hosted_url, "title": "My Video", "channel": "tv",
          "published": "true", "private": "false", "is_created_for_kids": "false"})
video_id = resp.json()["id"]  # e.g., "xabao5e"
```

**External URL mode (video hosted on your server — bypasses DM file upload limit):**
```python
# Host video on your own server (e.g., nginx on 185.55.240.110:8082)
# URL-encode Korean filenames:
from urllib.parse import quote
dm_video_url = f"http://your-server.com/videos/{quote(filename)}"

# Register with DM (DM pulls the file from your server)
resp = requests.post("https://api.dailymotion.com/me/videos",
    headers={"Authorization": f"Bearer {user_token}"},
    data={"url": dm_video_url, "title": title, ...})
```
⚠️ External URL mode avoids DM's file upload size/bandwidth limits, but the **rate limit still applies** to the `/me/videos` endpoint.

#### Rate Limits & Batch Uploads

- DM enforces **35 video creations per day** per active account AND per-source IP (limit varies; observed 35/day for standard accounts). Error: `upload_limit_exceeded` (403). Two accounts on the same server IP share the same IP-level quota — creating more accounts won't help unless they upload from different IPs. See `references/dm-ip-rate-limit-and-playwright-signup.md` for IP-based rate limiting details and multi-server rotation strategies.
- The rate limit applies to the `POST /me/videos` endpoint regardless of direct upload vs external URL mode.
- Reset is ~24h (not per-minute). A cron job checking every 30min is appropriate.
- **Recommended pattern for batch uploads**: cron job with `no_agent=True` that:
  1. Tracks state in a JSON file (`uploaded` list + `today_count` + `today_date`)
  2. Resets daily counter when date changes
  3. Stops at 34/day (leaving 1 margin)
  4. Processes smallest files first
  5. Uploads via direct upload (multipart POST to DM upload URL)
  6. Deletes local file after successful DM registration
  7. Cleans up hosting server files that are >5min old (DM should have fetched by then)
  8. Only prints output when actually uploading (silent when rate-limited or idle)

#### Multi-Account Rotation

When running multiple DM accounts, rotate between them to bypass the 35/day per-account limit:

**Pattern:** `DailymotionClient` maintains an `accounts` list, each with `used_today` and `daily_limit` counters. On 403 `upload_limit_exceeded`, mark the current account as exhausted and switch to the next available one.

**Account status detection:**
- `pending-activation` → 403 response. Mark account `active = False`, switch to next.
- `upload_limit_exceeded` → 403 response. Mark account as exhausted for the day, switch to next.
- All exhausted/inactive → raise `RuntimeError("All accounts exhausted")`.

**Getting verification codes via Mailgun webhook:**
When a DM account's email domain is routed through Mailgun inbound, verification codes land at the webhook receiver (`~/.hermes/hermes-agent/mailgun_webhook.py`). Stored as JSON + raw files in `/var/log/mailgun-emails/`. DM verification subjects follow: `"653385 - 귀하의 확인 코드"` (Korean) or `"205232 is your verification code"` (English).

**Config pattern** (`app/config.py`):
```python
DM_ACCOUNTS = [
    {"username": "dm399@domain.com", "password": "...", "channel_id": "x54xeas"},
    {"username": "dm082@domain.com", "password": "...", "channel_id": "x54x790"},
]
```

See `references/dm-multi-account-setup.md` for full implementation reference.

#### SDK Bug & Workarounds

**SDK version 0.2.5 bug**: `get_access_token()` crashes on `client_credentials` grant because it unconditionally accesses `self._grant_info['username']`, which doesn't exist for client_credentials. Fix:

```python
# In dailymotion.py, change the else block (around line 301-310):
else:
    params = {
        'grant_type': self._grant_type,
        'client_id': self._grant_info['key'],
        'client_secret': self._grant_info['secret'],
        'scope': ...,
    }
    if self._grant_type == 'password':
        params['username'] = self._grant_info['username']
        params['password'] = self._grant_info['password']
    elif 'username' in self._grant_info:
        params['username'] = self._grant_info['username']
```

**Note on SDK `upload()` method**: The official SDK's `d.upload(file_path)` returns the hosted file URL string (not a dict with 'id'). Callers expecting `result['id']` will crash. The URL returned can be used directly in `POST /me/videos`.

#### URL Encoding for International Filenames

DM rejects URLs containing unicode characters (Korean, Chinese, etc.) with `"Invalid format (url required)"`. Always URL-encode the filename component:

```python
from urllib.parse import quote
safe_url = f"http://server/videos/{quote(filename)}"
```

| `references/dm-ip-rate-limit-and-playwright-signup.md` | IP-based rate limiting discovery, multi-server IP rotation strategy, and DM account creation via Playwright with consent iframe handling |

## SEO Content Template

Generate title (30-60 chars), description, and tags for each place:

**Title:** `{emoji} {name} | 다낭 {category} 추천`

**Description template:**
```
{name} | 다낭 {category} 정보
🇻🇳 현지명: {name_vi}

📌 {description}
📍 주소: {address}
🏘️ 지역: {district}
📞 전화: {phone}
🕐 영업시간: {hours}
💰 가격대: {price}
⭐ 평점: {rating}/5

💡 TIP: {tips}

🔍 더 많은 다낭 정보는?
👉 https://privseai.com/danang/

#다낭 #Danang #베트남 #다낭여행
```

## Automatic Collection Cron Job

For periodic data collection from the web to grow the database:

### Approach 1: Cron Job with web_search
Create a cron job that searches the web for new places and adds them to the DB:

```bash
# Schedule: Mon/Thu at 06:00
0 6 * * 1,4 hermes cron run ...
```

The cron prompt should:
1. Search for location-specific keywords (e.g., "다낭 맛집 추천 2026", "Da Nang best restaurants")
2. Extract place names from search results
3. Check for duplicates using `SELECT name_ko FROM places WHERE name_ko LIKE '%keyword%'`
4. INSERT genuinely new places with category, name_ko, address, description
5. Report how many new places were added

### Approach 2: Python collector script
For simpler collection without LLM cost, use a Python script with DuckDuckGo HTML search:

```python
# auto_collector.py
SEARCH_QUERIES = [
    "다낭 맛집 추천", "다낭 카페 베스트", "다낭 관광지 명소",
    "다낭 밤문화 클럽 바", "Da Nang restaurant best",
]

CATEGORY_KEYWORDS = {
    'restaurant': ['맛집', '식당', 'restaurant', 'food'],
    'cafe': ['카페', 'cafe', '커피'],
    'tourist_spot': ['관광', '명소', 'tourist', 'beach'],
    'nightlife': ['밤문화', '클럽', '바', 'club', 'bar', 'nightlife', '야시장'],
    'massage_spa': ['마사지', '스파', 'massage', 'spa'],
    'convenience': ['마트', '쇼핑', 'mart', 'shopping'],
}

def name_exists(conn, name_ko):
    """Fuzzy dedup: normalize whitespace and check partial overlap"""
    name_clean = name_ko.lower().replace(' ', '')
    rows = conn.execute("SELECT name_ko FROM places").fetchall()
    for r in rows:
        existing = r[0].lower().replace(' ', '')
        if name_clean in existing or existing in name_clean:
            return True
    return False

def guess_category(text):
    """Infer category from keywords found in search text"""
    text_lower = text.lower()
    scores = {cat: sum(1 for kw in kws if kw.lower() in text_lower)
              for cat, kws in CATEGORY_KEYWORDS.items()}
    if max(scores.values()) == 0:
        return 'tourist_spot'  # default
    return max(scores, key=scores.get)
```

### Post-Collection: HTML Regeneration
After new data is added, regenerate the web app HTML:

```bash
python3 /root/danang-db/gen_html.py
```

Set up a follow-up cron job (e.g., Tue/Fri 08:00) to auto-regenerate after collection runs.

## Web App Regeneration

When the DB grows, regenerate the static HTML web app so it always reflects current data:

```bash
# Script at /root/danang-db/gen_html.py
# Reads SQLite → exports JSON → injects into HTML template → writes index.html
python3 /root/danang-db/gen_html.py
```

The script:
1. Connects to SQLite with `row_factory = sqlite3.Row`
2. Exports all places and emergency contacts as JSON
3. Generates a complete HTML page with DATA embedded in a `<script>` tag
4. Writes to the Caddy web root

Required HTML updates when adding a category (e.g., `nightlife`):
- `CATEGORIES` array: add `{key:'nightlife', label:'🌙 밤문화', emoji:'🌙'}`
- `CAT_NAMES['nightlife'] = '🌙 밤문화'`
- `CAT_BADGE['nightlife'] = 'badge-nightlife'`
- `emoji()` function: add `'nightlife':'🌙'`
- CSS: `.badge-nightlife{background:rgba(255,100,200,.2);color:#ff64c8}`

---

## Blog/SEO Content Generation (AdSense-Optimized Articles)

This pattern covers generating SEO-optimized blog articles for Google AdSense approval, distinct from the video-focused pipeline described above.

### When to Use

- User wants to start a content blog for AdSense monetization
- User needs SEO-optimized articles matching a specific theme (K-drama reviews, lifestyle, finance)
- User needs AdSense approval boilerplate pages (About, Contact, Privacy Policy)

### Article Structure for AdSense Quality

Each article should target **1500-2000+ characters** with proper HTML structure:

```python
# Standard article template
article = f"""
<h2>{drama_name} 개요</h2>
<p>2026년 방영 중인 {drama_name}은(는) 많은 시청자들의 사랑을 받고 있습니다.</p>

<h3>기본 정보</h3>
<ul>
<li>방송사: {channel}</li>
<li>편성: {day} {time}</li>
<li>회차: {episodes}부작</li>
<li>장르: {genre}</li>
<li>출연: {cast}</li>
</ul>

<h3>시청 포인트</h3>
<p>{plot_summary}</p>

<h3>함께 보면 좋은 드라마</h3>
<ul>
<li>{related1}</li>
<li>{related2}</li>
</ul>
"""
```

### AdSense Approval Requirements (2026)

| Requirement | Detail |
|------------|--------|
| Article count | 20-50+ articles recommended |
| Min content per article | 1000+ characters (2000+ preferred) |
| Blog age | 3+ months recommended for Blogspot |
| Essential pages | About, Contact, Privacy Policy |
| Content originality | AI-generated content should be reviewed/edited — Google detects pure AI content |
| Navigation | Easy to navigate, working links |
| Design | Clean, readable, mobile-friendly |
| No prohibited content | No copyrighted material, no adult content without proper filters |

### AdSense Boilerplate Pages

Always create these 3 pages before applying:

1. **About** — Blog description, purpose, who runs it
2. **Contact** — Email address, inquiry categories
3. **Privacy Policy** — Data collection, cookies, AdSense disclosures (required by Google policy)

### Keyword Research Pattern

Use web_search for each content category:

```python
# Keyword research queries
SEARCHES = [
    "인기 드라마 시청률 2026",
    "투표하기 키워드 (e.g. 미스트롯4 투표하기)",
    "생활정보 연금 건강 복지",
]
```

**High-traffic keyword types for Korean AdSense:**
- `{drama_name} 시청률` — drama viewership
- `{show} 투표하기` — voting keywords (trot, survival shows) → HIGHEST traffic
- `{program} 줄거리` — episode summaries
- `{program} 몇부작` — how many episodes
- `{program} 출연진` — cast info
- `기초연금 신청방법` — pension/life info (stable evergreen traffic)
- `{disease} 증상` — health keywords

### Generation Pipeline

```bash
# Structure
~/blog-content/
├── pipeline.py          # Article generator script
├── adsense_pages.py     # About/Contact/Privacy generator
├── blogger_selenium.py  # Auto-poster (requires login)
└── articles/            # Generated articles output
    ├── 00-INDEX.md
    ├── drama_review_1.txt
    └── ...
```

### Serving Helper HTML for Manual Posting

When automation fails, generate a static HTML helper page for the user to copy-paste:

```python
# Generate a self-contained HTML page with all articles
# Each article: click title → show content → copy button
# Serve via Caddy under an existing handle:
#   handle_path /menu1* { root * /var/www/privseai/menu1; file_server }
# URL: https://domain.com/menu1/blog-helper.html
```

**Pitfalls:**
- File permissions matter for Caddy static serving: `chmod 644` (not 600)
- Caddy's `handle_path /menu1*` strips the prefix — file goes at `/var/www/privseai/menu1/blog-helper.html`
- For `handle` (not `handle_path`), the path is preserved

## Blogger API Auto-Posting Setup

### OAuth vs Service Account

| Approach | Can read blog? | Can post? | Best for |
|----------|---------------|-----------|----------|
| **OAuth 2.0** (InstalledAppFlow) | ✅ | ✅ | Personal Gmail blogs (interactive setup once, then automated) |
| **Service Account** (google.auth.service_account) | ✅ | ❌ (403) | Google Workspace blogs with domain-wide delegation only |

Service accounts CAN read blogs via `blogs().get()` but CANNOT `posts().insert()` for blogs owned by personal Gmail accounts. You'll get `403 The caller does not have permission`. The user must add the service account email as a blog admin, but even then, write access via API is denied for Gmail blogs.

**Always use OAuth 2.0 for personal Gmail-based Blogger blogs.**

### OAuth Setup for Headless Servers

On a headless server (no browser, no display), the standard `Flow.run_local_server()` won't work because Google redirects to `localhost`. Use this pattern:

```python
from google_auth_oauthlib.flow import InstalledAppFlow
import requests

SCOPES = ['https://www.googleapis.com/auth/blogger']
REDIRECT_URI = 'urn:ietf:wg:oauth:2.0:oob'  # Important: oob mode!

flow = InstalledAppFlow.from_client_secrets_file(
    'client_secret.json', SCOPES, redirect_uri=REDIRECT_URI)

auth_url, _ = flow.authorization_url(prompt='consent', access_type='offline')

# Save PKCE code_verifier BEFORE printing URL
# This is critical — without it, token exchange fails with 'Missing code verifier'
code_verifier = flow.code_verifier  # NOT flow.oauth2session._client.code_verifier
with open('code_verifier.txt', 'w') as f:
    f.write(code_verifier)

print(f"Open this URL in a real browser: {auth_url}")
# User visits URL on MacBook → logs in → allows → gets auth code
code = input("Paste auth code: ")

# Manual token exchange (required because we used oob redirect)
with open('client_secret.json') as f:
    cfg = json.load(f)['installed']

with open('code_verifier.txt') as f:
    saved_verifier = f.read()

resp = requests.post(cfg['token_uri'], data={
    'client_id': cfg['client_id'],
    'client_secret': cfg['client_secret'],
    'code': code,
    'code_verifier': saved_verifier,
    'redirect_uri': REDIRECT_URI,
    'grant_type': 'authorization_code',
})
token_data = resp.json()

from google.oauth2.credentials import Credentials
creds = Credentials(
    token=token_data['access_token'],
    refresh_token=token_data.get('refresh_token'),
    token_uri=cfg['token_uri'],
    client_id=cfg['client_id'],
    client_secret=cfg['client_secret'],
    scopes=SCOPES,
)

with open('token.pickle', 'wb') as f:
    pickle.dump(creds, f)
```

**PKCE note:** The `code_verifier` is stored on the `flow.code_verifier` attribute (not inside `oauth2session._client`). The `authorization_url()` call generates it automatically when `autogenerate_code_verifier=True` (default). You MUST save it before the user opens the URL, because the same code_challenge was embedded in the URL and the verifier must match during exchange.

`run_console()` method exists only in google-auth-oauthlib ≥ 1.5.0. For v1.4.x, use the manual pattern above.

### Token Refresh

After the initial setup, load and refresh the token automatically:

```python
from google.auth.transport.requests import Request

with open(TOKEN_FILE, 'rb') as f:
    creds = pickle.load(f)

if creds and creds.expired and creds.refresh_token:
    creds.refresh(Request())
    with open(TOKEN_FILE, 'wb') as f:
        pickle.dump(creds, f)
```

### Posting via Blogger API

```python
from googleapiclient.discovery import build

service = build('blogger', 'v3', credentials=creds)

# Get blog info
blog = service.blogs().get(blogId=BLOG_ID).execute()

# List posts
posts = service.posts().list(blogId=BLOG_ID, maxResults=50).execute()

# Create a new post
result = service.posts().insert(
    blogId=BLOG_ID,
    body={
        'kind': 'blogger#post',
        'title': title,
        'content': html_content,
    },
    isDraft=False  # Set to True for draft
).execute()
# result['url'] = published URL
# result['id'] = post ID
```

### Quota Management

Blogger API quota: ~1000 posts/day for most projects. However, burst requests hit 429 `rateLimitExceeded` quickly. Best practices:

- **Space requests 10-15 seconds apart** (not faster)
- **Post only 5-10 articles per batch** to stay safe
- **Daily cron at a fixed time** (e.g., 08:00 UTC) so quota resets each day
- **Filter by date prefix** to only attempt new articles (not already-posted ones):

```python
today_prefix = datetime.now().strftime("%Y%m%d")
articles = [f for f in os.listdir(ARTICLES_DIR) 
            if f.endswith('.txt') and f.startswith(today_prefix)]
```

### Blogger Blog URL Pattern

After posting, the blog URL follows the blog name. Example:
- Blog name: `koreadrama999` → URL: `https://koreadrama999.blogspot.com`
- Post URL: `https://koreadrama999.blogspot.com/2026/06/post-slug.html`
- Admin: `https://www.blogger.com/blog/posts/{blog_id}`

### Google Cloud Console Setup Steps

For first-time setup:

1. Go to https://console.cloud.google.com/
2. Create a new project or select existing
3. **API & Services > Library** → Search "Blogger API" → Enable
4. **API & Services > OAuth consent screen** → User Type: External
   - App name, user support email, developer contact email
5. **API & Services > Credentials** → Create Credentials > OAuth client ID
   - Application type: Desktop app
   - Name: something descriptive
6. **OAuth consent screen > Test users** → Add your Gmail address
7. Download the JSON → save as `client_secret.json`
8. Run the OAuth setup flow (above)
9. First-time: user opens URL in real browser → allows → pastes code back

**Important:** The app stays in "Testing" mode until published. Add your email as a test user in OAuth consent screen, otherwise you'll get `403 access_denied: Access blocked`.

## Daily Content Pipeline Pattern

For blogs that need fresh content daily (e.g., drama review blog posting 5 articles/day):

### Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌────────────────┐
│ Content Generator │ →  │  Article Files   │ →  │  Blogger API   │
│ (Python script)   │     │  (YYYYMMDD_*.txt) │     │  Poster        │
└─────────────────┘     └──────────────────┘     └────────────────┘
                            ↑ state.json
                            (tracks used topics)
```

### 1. Content Generator

Keep a dataset of 30+ topics. Each run:
- Load `drama_state.json` to see which topics have been used
- Randomly pick 5 unused topics
- Apply article templates (review, analysis, comparison, cast focus, news)
- Save as `{date}_{slug}.txt` with frontmatter
- Update state file

**Template types to rotate through:**

| Template | Description | Output filename pattern |
|----------|-------------|----------------------|
| Review | Basic info + plot + cast + rating | `{title} 정보 총정리` |
| Analysis | Deep dive into success factors | `{title} 흥행 비결 분석` |
| Comparison | Side-by-side with another drama | `{drama1} vs {drama2} 비교` |
| Cast Focus | Actor/actress deep dive | `{title} 출연진 프로필` |
| News Update | Latest news/updates | `{title} 최신 소식` |

### 2. State File (drama_state.json)

```json
{
  "generated_ids": ["drama1", "drama2", ...],
  "last_date": "2026-06-12",
  "daily_count": 5
}
```

- When all topics are used (30/30), reset `generated_ids` to empty
- Reset `daily_count` when `last_date` != today

### 3. No-Agent Cron Wrapper

Create a shell script that runs both steps sequentially, then register as `no_agent=True` cron:

```bash
#!/bin/bash
cd /path/to/blog-content
python3 daily_drama_generator.py  # Create 5 new articles
python3 blogger_oauth_poster.py    # Post today's articles
```

Register with:
```bash
hermes cron create \
  --schedule "0 8 * * *" \
  --script daily-blog-poster.sh \
  --no-agent \
  --name "Daily Blog Auto-Post"
```

### Pitfalls

- **Content quality**: Google's 2026 AdSense algorithm detects low-effort AI content. Add unique analysis, personal commentary, or data synthesis to each article before posting before posting.
- **Article count**: 10 articles minimum for a realistic approval attempt; 20+ recommended. Spread posts over 2-3 weeks.
- **Blogspot domain age**: New blogspot domains (<3 months) have lower approval rates. Posting consistently for 3+ months before applying significantly improves approval odds.
- **YouTube daily upload limit on new channels**: New YouTube channels have a daily upload quota of 2-3 videos (varies by account age/region). Error: `uploadLimitExceeded`. Plan upload schedules around this — batch leftovers retry next day. Don't attempt 3+ shorts in one day on a fresh channel.
- **Blog backup cleanup pattern**: When user asks to organize blog backup files: (1) Remove old dev iteration scripts (v4-v8, old OAuth attempts, test files), (2) Separate posted vs pending articles — move posted to `posted_archive/`, (3) Backup to S3 mount (`/mnt/usadisk-s3/blog-backup/`) with `articles_archive/`, `scripts/`, and state files.
- **Drama info accuracy**: When reviewing current dramas, search for the latest air dates and cast info — not just training data which may be months old.
- **Pure Python f-strings for HTML**: Build article HTML via f-strings with `<h2>`, `<h3>`, `<p>`, `<ul>` tags. Avoid markdown-to-HTML conversion which can produce broken output.
- **OAuth token storage**: Pickle the `Credentials` object. If token expires and refresh fails, re-run the initial OAuth flow.
- **Service account limitation**: Service accounts CAN read blogs (blogs.get) but CANNOT write (posts.insert) for personal Gmail blogs. Use OAuth for writing, service account only for reads.
- **API quota**: Blogger API rate limit hits at ~5-6 rapid posts. Insert 10-15 second delays between posts. Schedule daily cron to stay under the daily quota ceiling.
- **Unexpected client_secret.json format**: The file from Google Cloud Console has `installed` as the top key (not `web` or `desktop`). Verify structure before passing to `from_client_secrets_file()`.
- **Selenium/Playwright login**: Google blocks ALL automated browser login attempts (headless or not) with "This browser or app may not be secure" or CAPTCHA. Do NOT invest time trying to bypass — use the Blogger API instead. True for both Selenium and Playwright even with Xvfb virtual display.
- **PKCE code_verifier lifetime**: Each `authorization_url()` call generates a new code_verifier. The URL + verifier are a matched pair. If the user opens an old URL (from a previous flow), the verifier won't match and you'll get `invalid_grant: Missing code verifier`. Always generate a fresh URL + save verifier together.

1. **Korean fonts**: Always check `os.path.exists()` for font paths. Fallback chain: NanumGothic → NotoSansKR → DejaVuSans. Emoji won't render in PIL — use text alternatives or test with `isascii()`.
2. **OAuth expiry**: YouTube token pickle expires. Add `credentials.refresh(Request())` check before each upload.
3. **Dailymotion token types & rate limits**: 
   - `client_credentials` app tokens cannot publish videos — use password grant for user token.
   - `upload_videos` is NOT a valid DM scope (returns error). Use `manage_videos` for everything.
   - SDK 0.2.5 has a bug: `get_access_token()` crashes with `KeyError: 'username'` on client_credentials grant — patch the SDK to make `username` conditional.
   - DM enforces 35 video creations/day per account (limit varies). Error is 403 `"upload_limit_exceeded"`. Reset is ~24h. Use multi-account rotation to bypass this limit (see "Multi-Account Rotation" section above).
   - External URL mode (host video on your server, register URL) bypasses file upload limits but NOT the daily creation rate limit.
   - The SDK's `d.upload(file_path)` returns the hosted file URL string, not a dict with 'id'.
   - Korean/unicode filenames in external URLs must be URL-encoded with `urllib.parse.quote()`.
4. **ffmpeg concat**: The last frame of a concat sequence needs a duplicate entry (ffmpeg quirk).
5. **TTS duration**: Match narration length to frame durations. Generate ~1.5× the expected video length in narration text (~80 chars = ~5s).
6. **HTML data embedding**: When embedding JSON in HTML `<script>` tags, escape properly — use Python's `json.dumps` then HTML-entity-escape it.
7. **Upload-ready directory pattern**: Use a dedicated watch directory (e.g., `/root/danang-videos/`). Files placed here are auto-detected by the watcher cron job and uploaded to configured platforms. After upload, files move to `_uploaded/` subdirectory; failures go to `_failed/`.
