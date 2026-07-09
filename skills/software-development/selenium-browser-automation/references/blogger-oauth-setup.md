# Blogger API v3 OAuth Setup

When browser automation for Google/Blogger login fails (headless detection, CAPTCHA), the **Blogger API v3 with OAuth 2.0** is the reliable alternative. No browser automation needed after initial OAuth consent.

## Prerequisites

- Python packages: `google-api-python-client`, `google-auth-oauthlib`, `google-auth-httplib2`, `requests`
- A Google Cloud project with Blogger API enabled
- OAuth 2.0 Desktop client credentials (`client_secret.json`)
- The user's email MUST be added as a **Test User** in OAuth consent screen (or app needs to be Published)

## Quick Start (Headless Server — PKCE Flow)

### Step 1: Google Cloud Console Setup (user does this once)

The user goes to https://console.cloud.google.com/ and:

1. Creates or selects a project (e.g., "다낭블로거")
2. **APIs & Services > Library** → enables **Blogger API**
3. **APIs & Services > OAuth consent screen** → User Type: **External** → fills app name, user email
4. **IMPORTANT**: In OAuth consent screen, add the user's own email as a **Test User** under "Test users" section. Without this, the auth URL returns "access_denied: App not verified"
5. **APIs & Services > Credentials** → **Create Credentials > OAuth client ID** → Type: **Desktop app**
6. Downloads the JSON file as `client_secret_XXXXX.apps.googleusercontent.com.json`

### Step 2: Transfer to Server

```bash
scp ~/Downloads/client_secret_*.apps.googleusercontent.com.json \
  root@SERVER_IP:/path/to/blogger_client_secret.json
```

### Step 3: Run OAuth Auth Flow (PKCE for Headless Servers)

**IMPORTANT**: `flow.run_local_server()` does NOT work on headless servers (no browser to redirect back to localhost). Use the **PKCE out-of-band** flow instead.

The key insight: `authorization_url()` generates a PKCE `code_verifier` + `code_challenge` pair. The `code_challenge` goes into the auth URL. When the user pastes back the auth code, you need the **same** `code_verifier` to exchange it. Save it before printing the URL.

```python
from google_auth_oauthlib.flow import InstalledAppFlow
import pickle

SCOPES = ['https://www.googleapis.com/auth/blogger']
SECRET_FILE = '/path/to/blogger_client_secret.json'
TOKEN_FILE = '/path/to/blogger_token.pickle'
VERIFIER_FILE = '/path/to/code_verifier.txt'

flow = InstalledAppFlow.from_client_secrets_file(
    SECRET_FILE, SCOPES,
    redirect_uri='urn:ietf:wg:oauth:2.0:oob'  # CRITICAL for headless
)

auth_url, _ = flow.authorization_url(prompt='consent', access_type='offline')

# Save the PKCE code_verifier BEFORE printing URL
with open(VERIFIER_FILE, 'w') as f:
    f.write(flow.code_verifier)  # flow.code_verifier, NOT flow.oauth2session._client.code_verifier

print(f"Open this URL in your MacBook browser:\n{auth_url}")
print("After approving, paste the auth code here:")
code = input("Auth code: ").strip()

# Exchange code using saved code_verifier
flow.fetch_token(code=code)
creds = flow.credentials

with open(TOKEN_FILE, 'wb') as f:
    pickle.dump(creds, f)
print(f"Token saved to {TOKEN_FILE}")
```

**Two-script pattern** (recommended for non-interactive terminals): See `/root/blog-content/blogger_oauth_v3.py` for the working implementation.

Script 1: Generate URL, save code_verifier, print URL
Script 2: Load code_verifier, exchange code, save token

**Pitfalls:**
- `flow.oauth2session._client.code_verifier` is often **None** — the verifier is stored at `flow.code_verifier` (flow-level attribute), not in the internal oauth2session client
- Do NOT use `pickle.dump(flow, ...)` to save state — the flow object contains unpicklable lambdas
- `flow.fetch_token(code=CODE)` only works if the flow was created with the SAME `redirect_uri='urn:ietf:wg:oauth:2.0:oob'` that generated the URL
- The first auth code from a URL with a different PKCE code_challenge will fail with `invalid_grant: Missing code verifier`

### Step 4: Post via API (no browser, automatic token refresh)

```python
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
import pickle

TOKEN_FILE = '/path/to/blogger_token.pickle'
BLOG_ID = 'your_blog_id_here'

with open(TOKEN_FILE, 'rb') as f:
    creds = pickle.load(f)

# Auto-refresh expired tokens
if creds and creds.expired and creds.refresh_token:
    creds.refresh(Request())
    with open(TOKEN_FILE, 'wb') as f:
        pickle.dump(creds, f)

service = build('blogger', 'v3', credentials=creds)

# Post an article
post = service.posts().insert(
    blogId=BLOG_ID,
    body={
        'title': 'My Post Title',
        'content': '<p>HTML content here</p>',
    }
).execute()

print(f"Posted! URL: {post.get('url')}")
```

## Service Account Approach (DO NOT USE for personal blogs)

Service accounts are Google Cloud identity objects — no user interaction needed for auth. However:

| Use Case | Result | Reason |
|----------|--------|--------|
| `blogs.get()` (read blog info) | ✅ Works | Blog is partially public |
| `posts().insert()` (write) | ❌ **403 Forbidden** | Personal Gmail-owned blogs reject service account writes |
| `with_subject()` (impersonation) | ❌ **401 unauthorized_client** | Requires domain-wide delegation (Google Workspace only) |

**Verdict**: Service accounts can READ but NOT WRITE to blogs owned by personal Gmail accounts. Even adding the service account email as a blog admin does NOT grant write access via the API. **Always use OAuth 2.0 (user consent) for posting.**

## Blogger Editor URL Formats

| Purpose | URL Pattern | Status |
|---------|-------------|--------|
| New post (API recommended) | `https://www.blogger.com/blog/post/create/{blog_id}` | Sometimes returns 404 |
| New post (old editor) | `https://www.blogger.com/blog/post/edit/{blog_id}` | Sometimes returns 404 |
| Posts list | `https://www.blogger.com/blog/posts/{blog_id}` | Reliable dashboard page |
| Settings | `https://www.blogger.com/blog/settings/{blog_id}` | Permissions, layout, etc. |

For posting, use the **API** (`service.posts().insert()`) — the URL-based editor may fail with "We can't locate your page" for unknown blog IDs or newer Blogger versions.

## API Methods

### List posts
```python
posts = service.posts().list(blogId=BLOG_ID).execute()
for p in posts.get('items', []):
    print(p['title'], p['id'], p.get('url'))
```

### Get blog info
```python
blog = service.blogs().get(blogId=BLOG_ID).execute()
print(blog['name'], blog['posts']['totalItems'], 'posts')
```

### Draft vs Publish
```python
# Draft
service.posts().insert(blogId=BLOG_ID, body=post_body, isDraft=True).execute()
# Published
service.posts().insert(blogId=BLOG_ID, body=post_body).execute()
```

## Token Lifecycle

- **Access token**: 1 hour expiry (auto-refreshed if `refresh_token` exists via `creds.refresh(Request())`)
- **Refresh token**: Long-lived, but may expire if not used for 6 months
- **Storage**: Keep the pickled token securely — losing it requires re-auth

## Error Handling

| Error | Cause | Fix |
|-------|-------|-----|
| `HttpError 403` (caller does not have permission) | Service account trying to write | Use OAuth 2.0, not service account |
| `HttpError 403` (access_denied) | Auth URL used before user added as test user | Add user to OAuth consent screen Test Users |
| `HttpError 404` | Wrong blog ID or blog URL format | Verify blog ID from Blogger dashboard URL |
| `HttpError 429` (rateLimitExceeded) | Too many requests too fast | Insert 10-15s delays between posts; wait 60-120s for quota to reset |
| `RefreshError` | Token revoked/expired | Run auth flow again |
| `TypeError: got multiple values` | Wrong function call | Check `posts().insert()` vs `posts().list()` syntax |
| `InvalidGrantError: Missing code verifier` | PKCE mismatch | Create NEW flow and NEW URL (don't reuse old auth code) |
| OAuth consent `access_denied` | "App not verified" / "App hasn't completed verification" | Add user email as Test User in OAuth consent screen, or Publish app |

## Rate Limits

- Default: **100 requests per day** (can be increased via GCP quota page)
- **Posting too fast**: Multiple `insert()` calls within seconds triggers 429 rateLimitExceeded
- **Mitigation**: Insert 1.5-15s delays between sequential posts (10-15s is safest for batch posting)
- **After 429**: Wait 60-120s before retrying. The quota recovers gradually.
- **Daily limit**: 100/day default. For batch posting >100 articles, request quota increase in GCP.

## Pitfalls Summary

1. **PKCE code_verifier must be saved** — `flow.code_verifier` (flow-level attribute), not the internal client object
2. **`flow.run_local_server()` won't work on headless servers** — use `redirect_uri='urn:ietf:wg:oauth:2.0:oob'` + `flow.fetch_token(code=CODE)` pattern
3. **Can't pickle `flow`** — Save just the `code_verifier` to a file, not the flow itself
4. **Service accounts don't work for writing** — personal Gmail blogs require user-consented OAuth
5. **Test users must be added first** — Without this, auth URL returns access_denied
6. **Blog ID from posts page URL** — The ID in `https://www.blogger.com/blog/posts/{NUMERIC_ID}` is the correct blog ID
7. **10-15s delay between posts** — Avoids rate limiting for batch operations

## Complete Script Templates

See these files on the server:
- `/root/blog-content/blogger_oauth_v3.py` — OAuth URL generation + code exchange + saved PKCE verifier
- `/root/blog-content/blogger_oauth_poster.py` — Full auto-poster with token management, MD-to-HTML, batch posting
- `/root/blog-content/blogger_service_key.json` — Service account key (read-only for personal blogs)

## Why This Beats Browser Automation

| Factor | Selenium / Playwright | OAuth API |
|--------|----------------------|-----------|
| Google detection | ❌ Always blocked (CAPTCHA/"not secure") | ✅ No browser needed |
| Reliability | ❌ CAPTCHA, timeouts, selector changes | ✅ Always works |
| Speed | ❌ 10-30s per post | ✅ 0.5-1s per post |
| Maintenance | ❌ Blogger UI changes break selectors | ✅ Stable API |
| Headless server | ❌ Requires Xvfb, still blocked | ✅ Pure Python |
| Batch posting | ❌ CAPTCHA on every login | ✅ 100/day API quota |
