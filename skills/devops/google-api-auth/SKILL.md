---
name: google-api-auth
description: >-
  Google API OAuth 2.0 인증 설정 — PKCE flow를 headless 서버에서 처리.
  서비스 계정 vs OAuth 선택 기준, token 발급/갱신, Blogger API 등 개인 데이터 API 연동.
triggers:
  - google oauth
  - blogger api
  - google api auth
  - google cloud console setup
  - oauth client_secret
remarks:
  - 서비스 계정은 G Suite 도메인 데이터나 GCP 리소스에만 사용. 개인 Gmail(data)는 OAuth 필요.
  - service_account → blogs.get(읽기) ✅, posts.insert(글쓰기) ✅ (Author 권한 부여 시)
  - service_account → pages.insert(페이지생성) ❌ 403 (Admin 권한 필요 — OAuth 유저토큰만 가능)
  - run_local_server()는 headless 서버에서 불가 → OOB redirect + 수동 code exchange로 대체.
---

# Google API OAuth 2.0 — Headless Server Setup

## Quick Start

### 1. Google Cloud Console 설정 (맥북에서 2분)

```
1. https://console.cloud.google.com/ → 새 프로젝트
2. API 및 서비스 > 라이브러리 → 원하는 API 검색 (e.g. Blogger API) → 사용 설정
3. API 및 서비스 > OAuth 동의 화면
   - User Type: 외부(External)
   - 앱 이름, 사용자 이메일 입력 → 저장
4. API 및 서비스 > 사용자 인증 정보
   - [+ 사용자 인증 정보 만들기] > OAuth 클라이언트 ID
   - 유형: 데스크톱 앱 → 만들기 → JSON 다운로드
5. (선택) OAuth 동의 화면 > 테스트 사용자 > + ADD USERS
   - 자신의 Gmail 추가 (Testing 모드면 필수)
```

### 2. 서버에 client_secret.json 복사

```bash
scp ~/Downloads/client_secret_*.json root@SERVER_IP:~/project/blogger_client_secret.json
```

### 3. OAuth Token 발급 (PKCE + OOB flow)

```python
from google_auth_oauthlib.flow import InstalledAppFlow
import requests

SCOPES = ['https://www.googleapis.com/auth/blogger']
SECRET_FILE = 'blogger_client_secret.json'
TOKEN_FILE = 'blogger_token.pickle'
VERIFIER_FILE = 'code_verifier.txt'
REDIRECT_URI = 'urn:ietf:wg:oauth:2.0:oob'

# Step A: Generate URL + save code_verifier
flow = InstalledAppFlow.from_client_secrets_file(
    SECRET_FILE, SCOPES, redirect_uri=REDIRECT_URI)

auth_url, _ = flow.authorization_url(prompt='consent', access_type='offline')

# SAVE code_verifier BEFORE user visits URL!
with open(VERIFIER_FILE, 'w') as f:
    f.write(flow.code_verifier)

print(f"URL: {auth_url}")
# => User opens URL on MacBook, approves, copies auth code

# Step B: Exchange code for token (use SAME code_verifier)
with open(VERIFIER_FILE) as f:
    code_verifier = f.read().strip()

with open(SECRET_FILE) as f:
    cfg = json.load(f)["installed"]

r = requests.post(cfg["token_uri"], data={
    "client_id": cfg["client_id"],
    "client_secret": cfg["client_secret"],
    "code": AUTH_CODE,  # from user
    "code_verifier": code_verifier,
    "redirect_uri": REDIRECT_URI,
    "grant_type": "authorization_code",
})
token_data = r.json()

from google.oauth2.credentials import Credentials
creds = Credentials(
    token=token_data["access_token"],
    refresh_token=token_data.get("refresh_token"),
    token_uri=cfg["token_uri"],
    client_id=cfg["client_id"],
    client_secret=cfg["client_secret"],
    scopes=SCOPES,
)

with open(TOKEN_FILE, 'wb') as f:
    pickle.dump(creds, f)
```

## Critical Pitfalls

### ❌ `flow.run_console()` does NOT exist
- `google-auth-oauthlib==1.4.0` lacks `run_console()` — was added in later versions
- 수동 OOB 교환으로 대체 (위 Step A+B)

### ❌ PKCE code_verifier must be saved BEFORE user visits URL
- `flow.authorization_url()` generates PKCE challenge embedded in URL
- Token exchange requires the matching `code_verifier`
- Source: `flow.code_verifier` (NOT `flow.oauth2session._client.code_verifier`)
- If verifier is lost, the auth code is useless → user must repeat the flow

### ❌ Service accounts CAN write posts but NOT pages in Blogger\n- `service_account.Credentials` → posts.insert() ✅ (if added as Author to the blog)\n- `service_account.Credentials` → pages.insert() ❌ 403 (needs Admin — use OAuth user token)\n- 개인 Gmail 블로그/Drive/YouTube 등은 사용자 OAuth 필요 (service account는 GCP 리소스/G Suite에 특화)

### ❌ No browser automation works for Google login
- Selenium headless ❌ ("This browser or app may not be secure")
- Playwright + Xvfb non-headless ❌ (CAPTCHA or blocked)
- undetected-chromedriver ❌ (times out or blocked)
- Google's bot detection is too sophisticated — API OAuth is the ONLY reliable path

## Script Pattern for Reuse

```python
def get_credentials(SECRET_FILE, TOKEN_FILE, SCOPES):
    """Load existing token or trigger OAuth flow."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    import pickle, os

    creds = None
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'rb') as f:
            creds = pickle.load(f)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            with open(TOKEN_FILE, 'wb') as f:
                pickle.dump(creds, f)
        else:
            # Run full OOB flow (generate URL → user approves → exchange)
            # ... (see Step A+B above)
            pass
    return creds
```

## YouTube API — Key Differences from Blogger

### Scope
```python
# YouTube Data API v3 — upload only
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
```

### Token File Format
- **Blogger/other APIs**: `pickle.dump(creds)` → load with `pickle.load()`
- **YouTube uploader**: `Credentials.from_authorized_user_file()` expects **JSON** format
  ```python
  # Save as JSON for YouTube:
  with open(TOKEN_FILE, "w") as f:
      json.dump({
          "token": creds.token,
          "refresh_token": creds.refresh_token,
          "token_uri": creds.token_uri,
          "client_id": creds.client_id,
          "client_secret": creds.client_secret,
          "scopes": creds.scopes,
      }, f, indent=2)
  ```
  When in doubt, check the uploader script — if it uses `from_authorized_user_file()`, save JSON.

### Consent Screen
- YouTube API requires OAuth consent screen with **test user added**
- Same Cloud Console process as Blogger (different project/client_secret OK)

## Blogger API — Rate Limits

- **Daily quota**: 10,000 requests/day (shared across all endpoints)
- **posts.insert** practical limit: ~5-6 posts before **HTTP 429 rateLimitExceeded**
- Best practice: **5 posts/day max** → schedule one daily batch
- After hitting 429, wait 60+ minutes for quota to partially recover

### Daily Posting Pattern

```python
# In poster script: only process TODAY's new files
today_prefix = datetime.now().strftime("%Y%m%d")
articles = sorted([f for f in os.listdir(ARTICLES_DIR)
                  if f.endswith(".txt") and f.startswith(today_prefix)])
```

### No-op Safe Poster
Always skip already-published articles by checking existing titles:

```python
existing = set()
for p in service.posts().list(blogId=BLOG_ID, maxResults=50).execute().get("items", []):
    existing.add(p["title"].strip().lower())
# then skip if title.strip().lower() in existing
```

## OOB Redirect Deprecation
- `urn:ietf:wg:oauth:2.0:oob` is **deprecated** by Google (Nov 2024+)
- Still works as of mid-2026 for Desktop app credentials
- Future alternative: `http://localhost:PORT` with `run_local_server()` via SSH tunnel
- For now, OOB is the simplest headless-server pattern

## References

See `references/` for:
- `blogger-api.md` — Blogger-specific setup (posting articles, blog ID verification)
- `youtube-api.md` — YouTube Data API differences (scope, token format)
- `pickle-token-extraction.md` — Extract tokens from broken google-auth pickle + raw REST API calls
