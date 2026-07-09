# Python urllib DNS API (Bash Token Special-Character Workaround)

When Cloudflare API tokens contain characters that cause bash shell expansion issues (e.g., `!` in token like `cfut_SDtQ7UX5vQwvGvQWn2LAqB1i5hVdwH7Ii1kWkV0O7558b543`), use Python's `urllib.request` instead of `curl` to avoid shell quoting problems.

## Problem

```bash
# ❌ This fails spectacularly in bash:
# - ! inside double quotes triggers history expansion
# - Single quotes break when passing JSON data
# - Token gets mangled before reaching curl

curl -s -X PUT "https://api.cloudflare.com/..." \
  -H "Authorization: Bearer cfut_xxx!xxx" \
  -d '{"content":"1.2.3.4"}'
# → bash: !xxx: event not found
```

## Solution: Python urllib

```python
import urllib.request
import json

zone_id = "ee0f4e5fddbb20c4c25c512a5418fb55"
token = "cfut_SDtQ7UX5vQwvGvQWn2LAqB1i5hVdwH7Ii1kWkV0O7558b543"  # No shell parsing

# ── DNS Record CRUD ──

# List records
url = f"https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records?name=sub.domain.com"
req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
resp = urllib.request.urlopen(req)
result = json.loads(resp.read())
for r in result.get('result', []):
    print(f"{r['type']} {r['name']} -> {r['content']} (id: {r['id']})")

# Update (PUT) existing record — requires record_id
url = f"https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records/{record_id}"
data = json.dumps({
    "type": "A",
    "name": "sub",
    "content": "1.2.3.4",
    "ttl": 120,
    "proxied": False
}).encode()
req = urllib.request.Request(url, data=data, headers={
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}, method='PUT')
resp = urllib.request.urlopen(req)
r = json.loads(resp.read())['result']
print(f"DNS updated: {r['type']} {r['name']} -> {r['content']}")

# Create (POST) new record
url = f"https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records"
data = json.dumps({
    "type": "A",
    "name": "newsub",
    "content": "5.6.7.8",
    "ttl": 120,
    "proxied": True
}).encode()
req = urllib.request.Request(url, data=data, headers={
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}, method='POST')
resp = urllib.request.urlopen(req)
r = json.loads(resp.read())['result']
print(f"Created: {r['type']} {r['name']} -> {r['content']}")

# Delete (DELETE) a record
url = f"https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records/{record_id}"
req = urllib.request.Request(url, headers={
    "Authorization": f"Bearer {token}"
}, method='DELETE')
resp = urllib.request.urlopen(req)
print("Deleted successfully")

# ── Cache Purge ──
url = f"https://api.cloudflare.com/client/v4/zones/{zone_id}/purge_cache"
data = json.dumps({"purge_everything": True}).encode()
req = urllib.request.Request(url, data=data, headers={
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}, method='POST')
resp = urllib.request.urlopen(req)
r = json.loads(resp.read())
print(f"Purge success: {r.get('success')}")
```

## When to Use This

- **Token has `!` characters** — bash treats `!` inside double quotes as history expansion
- **Token has `#` characters** — bash treats `#` as comment start
- **Token has `$` characters** — bash treats `$` as variable expansion
- **Writing automated scripts** that will run via cron/systemd (avoid shell quoting entirely)

## When to Stick with curl

- Token is alphanumeric only (no special chars)
- Interactive one-off commands
- Piping through `jq` for JSON processing

## Pitfalls

- `urllib.request.urlopen()` raises `urllib.error.HTTPError` on non-2xx responses. Wrap in `try/except` for production scripts.
- Python's `json.dumps` produces valid JSON — no need to worry about bash escaping of newlines or quotes.
- The token in Python source code is still a credential — don't commit it to git.
