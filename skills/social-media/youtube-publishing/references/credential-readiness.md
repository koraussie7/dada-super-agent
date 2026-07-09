# Credential Readiness Checks for Cron/Headless Runs

When running the video upload watcher as a cron job (headless, no user present), the agent should **always** check and report platform credential readiness — not just whether videos exist. This prevents the pipeline from appearing healthy while being completely unconfigured.

## Three Credential States

Each platform has three possible states:

| State | Meaning | Agent Response |
|-------|---------|----------------|
| **✅ Configured** | Credentials exist and look valid | Report "ready" — files exist, token not obviously stale |
| **⚠️ Missing values** | Config file exists but content is empty/placeholder | Report "not configured — file exists but values are empty" |
| **❌ Missing file** | Config file doesn't exist at all | Report "not configured — no credential file found" |

"Missing values" vs "Missing file" produce different user actions (edit existing file vs. acquire new credentials), so report them distinctly.

## YouTube Readiness Check

```python
from pathlib import Path
import pickle

DB_DIR = Path('/root/danang-db')
SECRET_FILE = DB_DIR / 'client_secret.json'
TOKEN_FILE = DB_DIR / 'youtube_token.pickle'

def check_youtube_readiness():
    """Return dict with status, files, and suggestions."""
    result = {'status': 'unknown', 'files': {}, 'suggestions': [], 'needs_interactive': False}
    
    # Check client_secret.json (required for initial auth)
    if not SECRET_FILE.exists():
        result['status'] = 'not_configured'
        result['files']['client_secret.json'] = 'MISSING'
        result['suggestions'].append(
            'Create Google Cloud project, enable YouTube Data API v3, '
            'download OAuth desktop client JSON → save as client_secret.json'
        )
        result['needs_interactive'] = True
    else:
        stat = SECRET_FILE.stat()
        result['files']['client_secret.json'] = f'OK ({stat.st_size}b, modified {stat.st_mtime})'
    
    # Check youtube_token.pickle (persisted OAuth token)
    if not TOKEN_FILE.exists():
        result['files']['youtube_token.pickle'] = 'MISSING'
        if SECRET_FILE.exists():
            result['suggestions'].append(
                'Run auth interactively once: python3 youtube_uploader.py --auth-only'
            )
            result['needs_interactive'] = True
    else:
        stat = TOKEN_FILE.stat()
        try:
            with open(TOKEN_FILE, 'rb') as f:
                creds = pickle.load(f)
            if creds.expired:
                if creds.refresh_token:
                    result['files']['youtube_token.pickle'] = f'OK (expired, refresh_token present)'
                else:
                    result['files']['youtube_token.pickle'] = f'EXPIRED (no refresh_token)'
                    result['suggestions'].append('Token expired with no refresh token — re-authenticate')
                    result['needs_interactive'] = True
            else:
                result['files']['youtube_token.pickle'] = f'OK (valid until approx {creds.expiry})'
        except Exception as e:
            result['files']['youtube_token.pickle'] = f'CORRUPT ({e})'
            result['suggestions'].append(f'Token file is unreadable — re-authenticate')
            result['needs_interactive'] = True
    
    if result['status'] == 'unknown' and not result['needs_interactive']:
        result['status'] = 'ready'
    
    return result
```

## Dailymotion Readiness Check

```python
import configparser
from pathlib import Path

DM_CONFIG = Path('/root/danang-db/dailymotion.ini')

def check_dailymotion_readiness():
    """Check DM config for populated credentials."""
    result = {'status': 'not_configured', 'files': {}, 'suggestions': []}
    
    if not DM_CONFIG.exists():
        result['files']['dailymotion.ini'] = 'MISSING'
        result['suggestions'].append(
            'Create dailymotion.ini with [dailymotion] section containing api_key and api_secret'
        )
        return result
    
    config = configparser.ConfigParser()
    config.read(str(DM_CONFIG))
    
    api_key = config.get('dailymotion', 'api_key', fallback='')
    api_secret = config.get('dailymotion', 'api_secret', fallback='')
    
    stat = DM_CONFIG.stat()
    result['files']['dailymotion.ini'] = f'OK ({stat.st_size}b)'
    
    if not api_key and not api_secret:
        result['status'] = 'placeholder_config'
        result['suggestions'].append(
            'dailymotion.ini exists but both api_key and api_secret are empty. '
            'Get credentials from Dailymotion Studio → Settings → Organization → API Keys'
        )
    elif not api_key or not api_secret:
        result['status'] = 'partially_configured'
        result['suggestions'].append(
            'Only one of api_key/api_secret is populated — check dailymotion.ini'
        )
    else:
        result['status'] = 'ready'
    
    return result
```

## Cron Job Reporting Template

When running as a cron (no user present), always include a **Platform Readiness Summary** alongside video results:

```
## Cron Run: Video Auto-Upload Watcher

### Platform Readiness
- **YouTube**: ✅ Ready (token valid, expires 2026-06-15)
- **Dailymotion**: ⚠️ Placeholder config — api_key/api_secret are empty

### Uploads
- New videos found: 0
- Previously uploaded: 3
- Previously failed: 1
```

or when entirely empty:

```
## Cron Run: Video Auto-Upload Watcher

### Platform Readiness
- **YouTube**: ❌ Not configured — client_secret.json missing
- **Dailymotion**: ❌ Not configured — api_key and api_secret empty in dailymotion.ini

### Uploads
- No videos in watch directory
- Everything idle until credentials are set up and videos are placed
```

### Minimizing Noise

If both platforms are unconfigured AND there are no videos, the reporter should be short — the user doesn't need a lecture every cycle. Format: a single line per platform, no long suggestions block repeated endlessly:

```
YouTube: not configured (client_secret.json missing)
Dailymotion: not configured (api_key/api_secret empty)
Videos: none pending → idle
```

## Health Check Script

For a standalone readiness check (no videos needed), run:

```python
from pathlib import Path, configparser
import pickle

results = {}

# YouTube
if not Path('/root/danang-db/client_secret.json').exists():
    results['youtube'] = '❌ client_secret.json missing'
elif not Path('/root/danang-db/youtube_token.pickle').exists():
    results['youtube'] = '⚠️ client_secret.json exists but token not generated'
else:
    results['youtube'] = '✅ Token file present'

# Dailymotion
if not Path('/root/danang-db/dailymotion.ini').exists():
    results['dailymotion'] = '❌ dailymotion.ini missing'
else:
    cfg = configparser.ConfigParser()
    cfg.read('/root/danang-db/dailymotion.ini')
    k = cfg.get('dailymotion', 'api_key', fallback='')
    s = cfg.get('dailymotion', 'api_secret', fallback='')
    if k and s:
        results['dailymotion'] = '✅ api_key + api_secret populated'
    else:
        results['dailymotion'] = '⚠️ Placeholder config (empty values)'

for platform, status in results.items():
    print(f'{platform}: {status}')
```
