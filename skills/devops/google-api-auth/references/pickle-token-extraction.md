# Token Extraction from Broken google-auth Pickle

When `google-auth` has import errors (e.g. missing `_regional_access_boundary_utils`), `pickle.load()` on `blogger_token.pickle` crashes. Extract tokens directly from binary:

## Extract Access Token (ya29.*)

```python
with open('blogger_token.pickle', 'rb') as f:
    raw = f.read()

idx = raw.find(b'ya29')
end = idx
while end < len(raw) and 32 <= raw[end] < 127:
    end += 1
access_token = raw[idx:end].decode('ascii')
```

## Extract Refresh Token (1//*)

```python
idx = raw.find(b'1//')
end = idx
while end < len(raw) and 32 <= raw[end] < 127:
    end += 1
refresh_token = raw[idx:end].decode('ascii')
```

## Refresh Token via REST (no google-auth library)

```python
import urllib.request, urllib.parse, json

data = urllib.parse.urlencode({
    'client_id': 'YOUR_CLIENT_ID.apps.googleusercontent.com',
    'client_secret': 'GOCSPX-xxxxx',
    'refresh_token': refresh_token,
    'grant_type': 'refresh_token',
}).encode()

req = urllib.request.Request(
    'https://oauth2.googleapis.com/token',
    data=data,
    headers={'Content-Type': 'application/x-www-form-urlencoded'}
)
with urllib.request.urlopen(req, timeout=30) as resp:
    result = json.loads(resp.read())
new_access_token = result['access_token']
```

## REST API Call with Raw Token (no google-api-python-client)

```python
import urllib.request, urllib.error, json

headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json',
}

def api_call(method, url, body=None):
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors='replace')

# Example: create Blogger page
BLOG_ID = "8771133125990326396"
code, result = api_call('POST',
    f'https://www.googleapis.com/blogger/v3/blogs/{BLOG_ID}/pages',
    {'kind': 'blogger#page', 'title': 'Page Title', 'content': '<p>HTML content</p>'}
)
```

## When to Use This

- `google-auth` package has broken imports and `pickle.load()` fails
- You need a quick one-shot API call without installing the full google API client
- Refreshing a token where `creds.refresh(Request())` fails due to library mismatch

## client_id / client_secret Location

Found in `blogger_client_secret.json`:
```json
{"installed":{"client_id":"...","client_secret":"GOCSPX-...",...}}
```
