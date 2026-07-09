# YouTube OAuth Token Re-Auth Workflow

## When to Use

The uploader hangs silently for 600s (max timeout), exits with code 124, produces no output, and `--status` passes but no uploads happen. Or the API returns `invalid_grant: Bad Request`.

**Root cause**: The stored refresh token has expired or been revoked. Google OAuth refresh tokens for apps in "Testing" status expire after 7 days of inactivity. The uploader's `get_authenticated_service()` tries to refresh → fails → falls through to `run_local_server()` (headless hang).

## Recovery Steps

### 1. Delete the stale token

```bash
rm -f ~/.youtube/token.json
```

This ensures `get_authenticated_service()` doesn't pick up the expired token and try to refresh it. Without this, the OOB flow may still load the old creds.

### 2. Generate auth URL

```bash
cd /root/scripts && python3 youtube_oauth.py
```

This prints a Google OAuth URL (one long `https://accounts.google.com/o/oauth2/auth?...` line between `URL_BEGIN` and `URL_END` markers). It also saves a `code_verifier` to `/root/blog-content/yt_code_verifier.txt` for the PKCE exchange.

### 3. User authorizes on their Mac/desktop

Send the URL to the user. They must:
- Open it in a browser on their local machine (not the headless server)
- Log in with the YouTube channel owner's Google account
- Click "Allow" on the OAuth consent screen
- Copy the authorization code (a long string of letters/digits)

> **If you get `403: access_denied`**: The channel owner's email is not added as a Test User in the Google Cloud Console → OAuth consent screen. Add it under "Test users" and save.

### 4. Exchange code for token

```bash
cd /root/scripts && python3 youtube_oauth.py exchange <PASTE_CODE_HERE>
```

This:
- Reads the saved `code_verifier` from `/root/blog-content/yt_code_verifier.txt`
- POSTs to `https://oauth2.googleapis.com/token` with the code + verifier
- Saves the full token (including fresh `refresh_token`) to `~/.youtube/token.json`
- Deletes the `code_verifier.txt` temp file

Expected output:
```
TOKEN_SAVED
REFRESH:YES
```

### 5. Verify

```bash
cd /root/scripts && python3 -c "
import json
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

with open('/root/.youtube/token.json') as f:
    creds = Credentials.from_authorized_user_info(json.load(f))
service = build('youtube', 'v3', credentials=creds, cache_discovery=False)
print(f'Auth OK — service: {service}')
"
```

Should print `Auth OK — service: <...>` in under 2s.

### 6. Test upload (single short)

```bash
cd /root/scripts && python3 youtube_shorts_uploader.py --batch --max 1
```

This uploads the 1 newest pending short. If it works, the token is fully functional. Proceed with `--batch` for the rest.

## Scripts

| Script | Purpose |
|--------|---------|
| `/root/scripts/youtube_oauth.py` | **Primary re-auth script.** OOB flow, saves code_verifier, supports `exchange` subcommand. |
| `/root/scripts/youtube_oauth_setup.py` | Older v1 of the re-auth script (Jun 7). May work but prefer `youtube_oauth.py`. |
| `/root/scripts/youtube_shorts_uploader.py` | Uploads shorts after token is refreshed. Use `--batch` or `--batch --max N`. |

## Prevention

- Publish the Google Cloud project to **"In production"** status (requires OAuth verification). Production refresh tokens never expire.
- Or: set a cron job to make one API call per week (e.g., `channels.list` with a lightweight quota cost) to keep the refresh token alive while in Testing status.
- Or: add a token-freshness pre-check in the cron wrapper that compares `expiry` in `token.json` against current time and exits with a clear message before the uploader hangs.

## Diagnostic Commands

```bash
# Check token file (expiry + refresh_token existence)
cat ~/.youtube/token.json | python3 -c "import sys,json; d=json.load(sys.stdin); print('Has refresh:', d.get('refresh_token','')[:20]+'...'); print('Expiry:', d.get('expiry','unknown'))"

# Count uploaded/pending
python3 /root/scripts/youtube_shorts_uploader.py --status

# Check actual auth (this DOES call the API — unlike --status)
python3 -c "
import json
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
try:
    c = Credentials.from_authorized_user_info(json.load(open('/root/.youtube/token.json')))
    s = build('youtube', 'v3', credentials=c, cache_discovery=False)
    r = s.channels().list(part='snippet', mine=True).execute()
    print(f'Auth valid: {r[\"items\"][0][\"snippet\"][\"title\"]}')
except Exception as e:
    print(f'Auth FAILED: {e}')
"
```
