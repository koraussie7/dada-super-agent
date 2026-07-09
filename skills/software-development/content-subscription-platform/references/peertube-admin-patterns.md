# PeerTube Admin Patterns

API access, password reset, and common admin operations for self-hosted PeerTube (source install at /opt/peertube-fork).

## API Access via Host Header Bypass

PeerTube's OAuth client endpoint (`/api/v1/oauth-clients/local`) returns **403 Forbidden** when accessed from `127.0.0.1` or incorrect hostnames. The configured webserver hostname in `config/production.yaml` determines which host is allowed.

**Fix: Send the correct Host header**

```bash
# Get OAuth client credentials
curl -s -H "Host: <WEBSERVER_HOSTNAME>:<PORT>" \
  "http://127.0.0.1:<PORT>/api/v1/oauth-clients/local"

# Example (when webserver.hostname = '15.204.211.233' on port 9004):
curl -s -H "Host: 15.204.211.233:9004" \
  "http://127.0.0.1:9004/api/v1/oauth-clients/local"
# → {"client_id":"...","client_secret":"..."}
```

**All subsequent API calls also need the Host header:**

```bash
# Login with Host header
curl -s -X POST "http://127.0.0.1:9004/api/v1/users/token" \
  -H "Host: 15.204.211.233:9004" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "client_id=...&client_secret=...&grant_type=password&username=root&password=..."

# API calls with token
curl -s -H "Host: 15.204.211.233:9004" \
  -H "Authorization: Bearer <TOKEN>" \
  "http://127.0.0.1:9004/api/v1/users/me"
```

## Password Reset via PostgreSQL

When PeerTube's admin password is lost (common on forks where the auto-generated password wasn't saved):

**Step 1: Generate bcrypt hash** (use Python to avoid shell `$` expansion issues)

```python
import bcrypt, os, subprocess
password = b"admin123"
salt = bcrypt.gensalt(rounds=10)
hashed = bcrypt.hashpw(password, salt).decode()

# Write SQL to file (not inline — shell eats $ signs)
sql_path = "/tmp/update_pw.sql"
with open(sql_path, 'w') as f:
    f.write(f'UPDATE "user" SET password = \'{hashed}\' WHERE username = \'root\';\n')
os.chmod(sql_path, 0o644)
```

**Step 2: Run via psql**

```bash
su - postgres -c "psql -d peertube -f /tmp/update_pw.sql"
```

**Step 3: Verify**

```bash
su - postgres -c "psql -d peertube -c 'SELECT id, username, password FROM \"user\";'"
```

**⚠️ Shell escaping pitfall**: Never pass `$2b$10$...` hashes directly in bash commands — bash interprets `$2b`, `$10`, etc. as variable references. Always use a temp SQL file or Python `subprocess`.

## Configured OAuth Environment

For the NestJS OnlyFans Service, PeerTube config is in `.env`:

```env
PEERTUBE_URL=http://localhost:9004
PEERTUBE_CLIENT_ID=89g7rbhhf4nwhouffoa87sff0kdq6nzw
PEERTUBE_CLIENT_SECRET=ey7LrxpIxxc3vKqNBmWLPUvzk4eXuMfe
PEERTUBE_ADMIN_USER=root
PEERTUBE_ADMIN_PASS=admin123
```

If PeerTube is re-installed or the database is reset, the OAuth client credentials change. Re-fetch them via the Host header trick above and update `.env`.

## Upload via PeerTube API

```python
import requests

url = "http://127.0.0.1:9004/api/v1/videos/upload"
headers = {"Authorization": f"Bearer {token}", "Host": "15.204.211.233:9004"}

with open(filepath, 'rb') as f:
    files = {'videofile': (filename, f, 'video/mp4')}
    data = {
        'name': name[:120],
        'description': desc[:1000],
        'privacy': '1',  # 1=public, 3=private
        'channelId': '1',
        'tags': 'tag1,tag2',
        'nsfw': 'true',
    }
    resp = requests.post(url, data=data, files=files, headers=headers)
```

## First-Run Notes

- PeerTube creates a `root` user with random password on first DB start (logged to console)
- A fresh PeerTube database creates a NEW OAuth client — previous `client_id`/`client_secret` values become invalid
- **Always save**: the admin password, and the OAuth client credentials from `/oauth-clients/local`
