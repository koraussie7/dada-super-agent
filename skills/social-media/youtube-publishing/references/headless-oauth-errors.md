# Headless Server YouTube OAuth — Error Guide

## The OOB (Out-of-Band) Flow

For headless servers, use `urn:ietf:wg:oauth:2.0:oob` redirect URI. This gives a code the user copies from the browser and pastes back into the terminal/chat.

```python
from google_auth_oauthlib.flow import InstalledAppFlow
flow = InstalledAppFlow.from_client_secrets_file('client_secret.json', ['https://www.googleapis.com/auth/youtube.upload'])
flow.redirect_uri = 'urn:ietf:wg:oauth:2.0:oob'
auth_url, _ = flow.authorization_url(access_type='offline', prompt='consent')
print(auth_url)  # → user visits this URL, gets code
code = input()   # → user pastes code
flow.fetch_token(code=code)
# token auto-saved with refresh_token
```

## Error Reference

### 403 access_denied — "앱이 인증 절차를 완료하지 않았습니다"

```
액세스 차단됨: K Drama Shorts Uploader은(는) Google 인증 절차를 완료하지 않았습니다
K Drama Shorts Uploader에서 Google의 인증 절차를 완료하지 않았습니다. 앱은 현재 테스트 중이며
개발자가 승인한 테스터만 앱에 액세스할 수 있습니다.
```

**Cause**: OAuth consent screen is in "Testing" mode and the user's email wasn't added as a Test User.

**Fix**:
```
Google Cloud Console → API 및 서비스 → OAuth 동의 화면
→ 아래로 스크롤 → '테스트 사용자' → '+ ADD USERS'
→ 업로드할 계정 이메일 입력 (예: interpiawaterloo@gmail.com)
→ 저장
```

**Korean UI path**: Google Cloud Console → OAuth 동의 화면 (OAuth consent screen) → 테스트 사용자 (Test users) → + ADD USERS

**Alternative**: Publish the app to "In production" status. But this triggers Google's verification process which can take days.

### client_secret is missing

```
HTTP 400: {"error": "invalid_request", "error_description": "client_secret is missing."}
```

**Cause**: The OAuth client was created as "Web application" type instead of "Desktop app" type. Web apps require client_secret for OOB flows, while Desktop apps use PKCE (no secret needed).

**Fix**: Create a new OAuth client with type "Desktop app":
```
Google Cloud Console → 사용자 인증 정보
→ + 사용자 인증 정보 만들기 → OAuth 클라이언트 ID
→ **데스크톱 앱** 선택 → 이름 입력 → 만들기
→ ⬇️ JSON 다운로드 (생성 직후에만 가능)
```

**Note**: If you navigated away after creating the client, the JSON download is no longer available. Google shows masked secrets:
```
Viewing and downloading client secrets is no longer available.
```
Solution: Click "Add a new client secret" to generate a new one (copy immediately) OR create a fresh client.

### 429 RESOURCE_EXHAUSTED — Gemini API

```
"You exceeded your current quota... limit: 0, model: gemini-2.0-flash"
```

**Cause**: Daily free tier quota (1,500 requests/day) exhausted. The `limit: 0` means the remaining quota is 0, not that the limit itself is 0.

**Fix**: Wait for daily reset (midnight UTC) or enable billing on the GCP project.

Note: The "limit: 0" error is also typical of projects that haven't had billing enabled. Even free tier requires billing setup now.

### 429 Rate Limited (with retry time)

```
"Please retry in 39.741839523s."
```

**Cause**: Per-minute rate limit (60 RPM on free tier). The server was hit multiple times in rapid succession.

**Fix**: Wait the specified `retryDelay` (usually 30-60 seconds) and retry.

### 403 quota exceeded — "Your prepayment credits are depleted"

```
"Your prepayment credits are depleted. Please go to AI Studio at https://ai.studio/projects to manage your project and billing."
```

**Cause**: The API key is on a paid billing plan with prepayment credits that have run out.

**Fix**: Top up credits or switch to a free-tier project.

### `GenerateRequestsPerDayPerProjectPerModel-FreeTier`

Multiple keys on the same GCP project share the same daily quota. Creating new API keys doesn't help — they all count toward the same daily limit. Create a new PROJECT if you need fresh quota.

## Key Types That DON'T Work for YouTube Upload

| Type | Example | Why fails |
|------|---------|-----------|
| API Key | `AIzaSyB4zqRYMsPhLdBocUtt7f0ckTZMvefbcZk` | Read-only, YouTube API requires OAuth |
| ADC credentials | `gcloud auth application-default-login` → JSON with refresh_token | Scope is `cloud-platform`, not `youtube.upload` |
| Service account email | `drama-389@our-axon-498620-p9.iam.gserviceaccount.com` | No real YouTube channel; needs domain-wide delegation |
| OAuth access token | `AQ.Ab8RN6L1RPaEw2YHP-WbYsOzLoE_Cup0FnQoUNOkYflScT5g7A` | Unknown format, not valid Google OAuth |

## What DOES Work

### Desktop App Client ID + OOB Flow (Recommended)

```
1. Google Cloud Console → Desktop App OAuth client → JSON download
2. OAuth 동의 화면 → 테스트 사용자에 이메일 추가
3. 서버에서 OOB URL 생성 → 사용자가 브라우저에서 방문
4. 로그인 + 동의 → 인증 코드 복사 → 서버로 전송
5. 서버가 코드 → refresh token 교환 → 이후 자동 업로드
```

**Token lifetime**: Refresh token lasts indefinitely unless revoked. Only ONE initial setup needed.

### Token Validation

```python
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

creds = Credentials.from_authorized_user_info(token_data)
if creds.expired and creds.refresh_token:
    creds.refresh(Request())  # auto-refresh, no user input needed
```

## Session History (June 2026)

This reference was created from a 3+ hour session debugging YouTube OAuth with a Korean user operating from Mac Pro + headless 225 server. Errors encountered in order:
1. 403 access_denied (test user not added) × 6+ attempts
2. client_secret missing (Web app instead of Desktop app)
3. Korean UI confusion ("테스트 사용자" section hidden on page)
4. Headless browser couldn't log into Google (blocked by Google security)
5. ADC credentials didn't have youtube.upload scope
6. Service account can't upload to consumer YouTube channels
7. Three different Gemini keys all quota-exhausted
8. Multiple Google Cloud projects (2511... vs 3606...)

**Lesson**: Add the test user FIRST, then the OOB flow works on first try. Everything else is a variant of this one missing step.
