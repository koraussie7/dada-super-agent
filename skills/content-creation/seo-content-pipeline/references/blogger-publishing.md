# Blogger Publishing Reference

## Overview

Two approaches for automated blog posting via Blogger API v3:
- **OAuth 2.0 (InstalledAppFlow):** User approves once in browser, auto-refreshes for ~6 months
- **Service Account (recommended):** No browser, no consent screen, no token refresh needed. Best for servers.

**Both avoid browser automation entirely** — Google blocks all automated login (Selenium, Playwright, undetected-chromedriver, even non-headless via Xvfb).

---

## Approach A: OAuth 2.0 (InstalledAppFlow)

### Prerequisites

Python packages:
```bash
pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib
```

### Step-by-Step OAuth Setup

#### Part A — User sets up Google Cloud (once, 2 min on their machine)

1. Go to https://console.cloud.google.com/
2. **Create a new project** (or select existing)
3. **Enable Blogger API**: API & Services > Library > search "Blogger API" > Enable
4. **Configure OAuth consent screen**: API & Services > OAuth consent screen
   - User Type: **External**
   - App name: anything (e.g. "Blog Poster")
   - User support email: the Google account email
   - Developer contact: same email
   - ⚠️ MUST add the blog owner's email as a **Test user** (in "Test users" section), otherwise any login attempt gets "Access blocked: app has not completed Google verification"
5. **Create OAuth 2.0 Client ID**: API & Services > Credentials
   - [+ Create Credentials] > OAuth client ID
   - Application type: **Desktop app**
   - Name: e.g. "Blog Poster"
   - Click Create → ⬇️ Download JSON
6. **Send JSON to server** via SCP:
```bash
scp ~/Downloads/client_secret_*.apps.googleusercontent.com.json \
  root@SERVER_IP:~/blog-content/blogger_client_secret.json
```

#### Part B — Server first-time auth (one-time, user approves on their own machine)

The server has no browser, so use the **urn:ietf:wg:oauth:2.0:oob** redirect flow:

```python
from google_auth_oauthlib.flow import InstalledAppFlow
import pickle

SCOPES = ['https://www.googleapis.com/auth/blogger']
flow = InstalledAppFlow.from_client_secrets_file(
    'blogger_client_secret.json', SCOPES,
    redirect_uri='urn:ietf:wg:oauth:2.0:oob')

auth_url, _ = flow.authorization_url(prompt='consent')
print(f"Auth URL (open on your machine):\n{auth_url}")

code = input("Enter authorization code: ").strip()
flow.fetch_token(code=code)
creds = flow.credentials
with open('blogger_token.pickle', 'wb') as f:
    pickle.dump(creds, f)
```

The user:
1. Opens the printed URL on their own machine (MacBook, etc.)
2. Logs in with their Google account
3. Clicks **"Allow"** on the consent screen
4. Copies the displayed authorization code
5. Pastes it into the server terminal

After that, tokens auto-refresh indefinitely (refresh token lasts ~6 months).

#### ⚠️ OAuth Consent Screen — "Test user" required

Apps in **Testing** mode (before Google verification) only allow access to explicitly added test users. If this step is skipped, the user gets:

> "Access blocked: AppName has not completed Google verification process"
> "The app is currently in testing mode and only developers and authorized testers can access it."

Fix: In Google Cloud Console > **API & Services > OAuth consent screen** > **Test users** section > **+ Add Users**, add the blog owner's email.

#### ⚠️ `run_console()` not available

`google-auth-oauthlib` versions < 1.5 don't have `run_console()`. Use the manual `authorization_url()` + `input()` pattern shown above.

---

## Approach B: Service Account (Recommended for Servers)

**Most reliable approach — no browser, no consent screen, no token refresh.**

### Setup

1. **Create a service account** in Google Cloud Console:
   - IAM & Admin > Service Accounts > + Create Service Account
   - Name: e.g. "blogger-auto-poster"
   - Click "Create and Continue" (no need to grant any roles)
   - Click "Done"

2. **Generate a key**:
   - Click the service account → Keys → Add Key → Create New Key → JSON
   - Download the JSON file

3. **Send the key to server**:
```bash
scp ~/Downloads/ornate-grin-*.json root@SERVER_IP:~/blog-content/blogger_service_key.json
```

### Usage

```python
from google.oauth2 import service_account
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/blogger']
creds = service_account.Credentials.from_service_account_file(
    'blogger_service_key.json', scopes=SCOPES)
service = build('blogger', 'v3', credentials=creds)

# READ works immediately:
blog = service.blogs().get(blogId=BLOG_ID).execute()
print(blog['name'])  # "한국드라마 리뷰"

# WRITE (posting) requires the service account to be invited:
# Blogger → Settings → Permissions → + 초대 → service account email → Admin
result = service.posts().insert(
    blogId=BLOG_ID,
    body={'title': title, 'content': html_content}
).execute()
```

### Key Differences from OAuth

| Aspect | OAuth 2.0 | Service Account |
|--------|-----------|-----------------|
| Browser needed | Yes (first time) | Never |
| Consent screen | Required + test user | Not needed |
| Token refresh | Auto (~6 months) | Not needed (key file) |
| Blog WRITE access | Immediately after auth | Must invite service account as Admin |
| Key file | client_secret.json (OAuth client) | service key JSON (SA key) |
| Best for | Interactive/desktop | Server automation |

---

## Post Articles via API (both approaches)

```python
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
import pickle

# --- Load credentials (OAuth) ---
with open('blogger_token.pickle', 'rb') as f:
    creds = pickle.load(f)
if creds.expired and creds.refresh_token:
    creds.refresh(Request())
    with open('blogger_token.pickle', 'wb') as f:
        pickle.dump(creds, f)

# --- OR load credentials (Service Account) ---
# from google.oauth2 import service_account
# creds = service_account.Credentials.from_service_account_file(
#     'blogger_service_key.json',
#     scopes=['https://www.googleapis.com/auth/blogger'])

service = build('blogger', 'v3', credentials=creds)

result = service.posts().insert(
    blogId=BLOG_ID,
    body={
        'title': title,
        'content': html_content,  # full HTML
    }
).execute()
print(f"Posted! ID: {result['id']}")
```

## Markdown-to-HTML Conversion

Blogger API expects HTML content. Convert simple markdown:

```python
import re, html as html_mod

def md_to_html(md_text):
    text = md_text
    text = re.sub(r'^### (.+)$', r'<h3>\1</h3>', text, flags=re.MULTILINE)
    text = re.sub(r'^## (.+)$', r'<h2>\1</h2>', text, flags=re.MULTILINE)
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    # Bullet lists
    in_list = False
    lines = text.split('\n')
    result = []
    for line in lines:
        if line.strip().startswith('- '):
            content = re.sub(r'^- ', '', line.strip())
            if not in_list:
                result.append('<ul>')
                in_list = True
            result.append(f'  <li>{html_mod.escape(content)}</li>')
        else:
            if in_list:
                result.append('</ul>')
                in_list = False
            result.append(line)
    if in_list:
        result.append('</ul>')
    text = '\n'.join(result)
    # Paragraphs
    text = re.sub(r'\n\n', '</p><p>', text)
    text = f'<p>{text}</p>'
    # Unescape allowed tags
    text = text.replace('&lt;h2&gt;', '<h2>').replace('&lt;/h2&gt;', '</h2>')
    text = text.replace('&lt;h3&gt;', '<h3>').replace('&lt;/h3&gt;', '</h3>')
    text = text.replace('&lt;b&gt;', '<b>').replace('&lt;/b&gt;', '</b>')
    text = text.replace('&lt;li&gt;', '<li>').replace('&lt;/li&gt;', '</li>')
    return text
```

## Token Lifecycle

### OAuth Token Lifecycle

| Event | What happens | Action needed |
|-------|-------------|---------------|
| First auth | User approves in browser | None (one-time) |
| Token expires (~1 hour) | `creds.refresh()` auto-refreshes | None (automatic) |
| Refresh token expires (~6 months) | User must re-auth | Re-run Part B |
| client_secret.json lost | Can't re-auth | Download from GCP Console again |

### Service Account Key

No refresh needed — the key JSON file is valid indefinitely. Treat it as a password and keep it secure.

## 📋 Quick-Start Script Template

```python
#!/usr/bin/env python3
"""Blogger Auto-Poster — works with both OAuth and Service Account"""
import os, pickle, sys
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from google.oauth2 import service_account

BLOG_ID = 'YOUR_BLOG_ID'

def get_creds(method='oauth'):
    """Get credentials. method='oauth' or 'service-account'."""
    if method == 'service-account':
        return service_account.Credentials.from_service_account_file(
            'blogger_service_key.json',
            scopes=['https://www.googleapis.com/auth/blogger'])
    
    # OAuth path
    if os.path.exists('blogger_token.pickle'):
        with open('blogger_token.pickle', 'rb') as f:
            creds = pickle.load(f)
    else:
        creds = None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            from google_auth_oauthlib.flow import InstalledAppFlow
            flow = InstalledAppFlow.from_client_secrets_file(
                'blogger_client_secret.json',
                ['https://www.googleapis.com/auth/blogger'],
                redirect_uri='urn:ietf:wg:oauth:2.0:oob')
            auth_url, _ = flow.authorization_url(prompt='consent')
            print(f"Auth URL:\n{auth_url}")
            code = input("Enter auth code: ").strip()
            flow.fetch_token(code=code)
            creds = flow.credentials
        with open('blogger_token.pickle', 'wb') as f:
            pickle.dump(creds, f)
    return creds

creds = get_creds('oauth')  # or 'service-account'
service = build('blogger', 'v3', credentials=creds)
# ... post articles ...
```

## ⚠️ PKCE Code Verifier — Critical for Headless Server OAuth

When generating the auth URL on a headless server, the PKCE `code_verifier` must be saved to exchange the code later. **You cannot create a new flow object for the exchange — it must use the same verifier.**

### Code Verifier Location

- **WRONG**: `flow.oauth2session._client.code_verifier` → `None`
- **RIGHT**: `flow.code_verifier` → the actual PKCE verifier string

The verifier is stored at the flow level, not inside the session client.

### Pattern: Save then Exchange

```python
# STEP 1 — Generate URL (on server, save code_verifier)
flow = InstalledAppFlow.from_client_secrets_file(
    'client_secret.json', SCOPES,
    redirect_uri='urn:ietf:wg:oauth:2.0:oob')
auth_url, state = flow.authorization_url(prompt='consent', access_type='offline')
with open('code_verifier.txt', 'w') as f:
    f.write(flow.code_verifier)  # REQUIRED for later exchange
print(auth_url)  # User opens this on their own machine
```

```python
# STEP 2 — Exchange code (user sends code back from their machine)
import requests, json
with open('code_verifier.txt') as f:
    code_verifier = f.read().strip()
with open('client_secret.json') as f:
    cfg = json.load(f)["installed"]
r = requests.post(cfg["token_uri"], data={
    "client_id": cfg["client_id"],
    "client_secret": cfg["client_secret"],
    "code": user_code,
    "code_verifier": code_verifier,
    "redirect_uri": 'urn:ietf:wg:oauth:2.0:oob',
    "grant_type": "authorization_code",
})
token_data = r.json()
if "error" in token_data:
    print(f"Error: {token_data['error']} — {token_data.get('error_description', '')}")
import json
with open('token.json', 'w') as f:
    json.dump(token_data, f)
```

### Why not pickle the flow?

```python
pickle.dump(flow, f)  # ❌ fails
# AttributeError: Can't pickle local object
# 'OAuth2Session.__init__.<locals>.<lambda>'
```

The `OAuth2Session` contains a non-picklable lambda. Save only the `code_verifier` string.

## Daily Content Pipeline + Cron

For daily automated posting, use a two-step no_agent cron:

### 1. Content Generator

`daily_drama_generator.py` — creates 5 unique articles from a 30-drama dataset with 5 templates:

- **dataset**: 30 Korean dramas (2025-2026) with id/title/platform/genre/cast/episodes/release/rating/desc
- **templates**: review, analysis, cast focus, news, comparison (pair of dramas)
- **state tracking**: `drama_state.json` tracks used drama IDs to avoid repeats (resets when all 30 used)
- **file naming**: `YYYYMMDD_safe_title.txt` with frontmatter (date-prefixed so only today's files get posted)
- **no deletion**: never removes existing files

### 2. Poster Script

`blogger_oauth_poster.py` — posts only today's files (by date prefix) to Blogger API:

```python
today_prefix = datetime.now().strftime("%Y%m%d")
articles = sorted([f for f in os.listdir(ARTICLES_DIR)
                   if f.endswith(".txt") and f != "00-INDEX.md"
                   and f.startswith(today_prefix)])
```

### 3. Cron Wrapper (no_agent shell script)

```
#!/bin/bash
cd /root/blog-content
python3 daily_drama_generator.py
python3 blogger_oauth_poster.py
```

Cron config:
- Schedule: `0 8 * * *` (daily 08:00 UTC = 17:00 KST)
- `no_agent: true` — runs script directly, no LLM cost
- Delivers to origin (telegram)

### Blogger API Rate Limits

The blog posting API has a ~5-6 post daily quota before hitting:
```
HttpError 429: Resource has been exhausted (e.g. check quota).
Details: rateLimitExceeded
```

The quota resets daily. If posting 5 articles/day, the quota is safe (under the threshold). If more posts are needed, spread them across multiple runs or add longer delays between posts.

## ❌ Deprecated: Browser Automation

**Google blocks all automated browser login as of 2026.** The following approaches no longer work reliably:
- Selenium headless/new → "browser not secure"
- Playwright headless → same block
- Playwright non-headless + Xvfb → triggers CAPTCHA then block
- undetected-chromedriver → still detected
- App passwords → SMTP/IMAP only, not for web login
- Cookie persistence → cookies expire within hours

## AdSense Approval Content Strategy

### Requirements (2026 기준)
1. **10-20+ quality articles** before applying
2. **About page, Contact page, Privacy Policy page** (essential)
3. **1500-2000+ characters per article** (not too short)
4. **Original content** (AI content needs human editing pass)
5. **Clean design** with navigation
6. **No prohibited content** (copyright, adult, gambling)
7. **Domain age** — blogspot.com subdomains benefit from 3+ months age

### Korean AdSense Approval Tips
- Apply for Naver AdPost FIRST (easier approval) then Google AdSense
- Korean reviewers check: 맞춤법 (spelling), 콘텐츠 깊이 (depth), 업데이트 주기 (frequency)
- Post daily for 2-3 weeks before applying
- Include real data: 시청률 수치, 출연진 정보, 구체적 날짜

### Drama Review Content Template

| Section | Content | SEO Value |
|---------|---------|-----------|
| Title | "참교육 줄거리, 출연진, 시청률, 몇부작? 총정리" | Keyword in title |
| Intro | Basic info table (channel, cast, episodes) | Structured data |
| Plot | 2-3 paragraph synopsis | Semantic content |
| Cast | Actor profiles + roles | Entity SEO |
| Ratings | Viewership data + comparison | Timely content |
| Where to watch | Platform + schedule | Transactional |
| FAQ | 2-3 questions | Rich snippet target |

## Pitfalls

- **Service Account needs blog permission for WRITE** — READ works immediately (blogs.get), but posts.insert returns 403 "caller does not have permission" until the service account email is added as an Admin in Blogger → Settings → Permissions
- **OAuth consent screen requires test user** — without adding the user as a test user, the auth URL returns "access_denied" 403 error
- **Redirect URI must be `urn:ietf:wg:oauth:2.0:oob`** on headless servers (not `http://localhost:8080`)
- **`run_console()` not in old auth-lib** — google-auth-oauthlib <1.5 doesn't have `run_console()`; use manual `authorization_url()` + `input()` pattern
- **Google detects headless Chrome** — add user-agent override to avoid CAPTCHA
- **Blogger session expires** — cookies last ~24h, need re-login
- **ContentEditable input limits** — long text in Selenium send_keys() can truncate; send in chunks of 200 chars
- **Chrome version ≠ chromedriver version** — use webdriver-manager for auto-matching
- **Korean text in headless Chrome** — set --lang=ko-KR and locale=ko-KR
- **No existing Google OAuth client** — Blogger API v3 requires a GCP project with Blogger API enabled
