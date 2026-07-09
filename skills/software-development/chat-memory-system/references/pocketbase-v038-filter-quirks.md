# PocketBase v0.38 Filter Quirks

Discovered 2026-05-24 while building DADA-AI Chat Memory System.

## Bug: sort parameter breaks filter queries

Tested on PocketBase v0.38.2:

```bash
# WORKING — filter only, no sort
curl "http://localhost:8090/api/collections/chat_messages/records?filter=session%3D'4vxlpoq9c0rw12r'"
# → 200, 2 items

# BROKEN — filter + sort
curl "http://localhost:8090/api/collections/chat_messages/records?filter=session%3D'4vxlpoq9c0rw12r'&sort=created"
# → 400 "Something went wrong while processing your request."

# BROKEN — filter + sort with %2B
curl "http://localhost:8090/api/collections/chat_messages/records?filter=session%3D'4vxlpoq9c0rw12r'&sort=%2Bcreated"
# → 400

# WORKING — filter + perPage (no sort)
curl "http://localhost:8090/api/collections/chat_messages/records?filter=session%3D'4vxlpoq9c0rw12r'&perPage=200"
# → 200, 2 items
```

**Fix**: Never use `sort` parameter with PocketBase v0.38 filters.

## Bug: URL-encoded quotes break filter parsing

httpx automatically URL-encodes `'` as `%27`. PocketBase v0.38 cannot parse this.

### The exact tested URLs:

```bash
# WORKING — = encoded, ' literal
curl "http://localhost:8090/api/collections/chat_messages/records?filter=session%3D'4vxlpoq9c0rw12r'"
# URL decoded: filter=session='4vxlpoq9c0rw12r'
# → 200 OK

# BROKEN — both = AND ' encoded
curl "http://localhost:8090/api/collections/chat_messages/records?filter=session%3D%274vxlpoq9c0rw12r%27"
# URL decoded: filter=session='4vxlpoq9c0rw12r'
# → 400 Bad Request
```

The URL-decoded strings are IDENTICAL but PocketBase treats them differently. This suggests PocketBase v0.38's filter parser operates on the raw query string before URL-decoding.

### Python fix using urllib.parse:

```python
import urllib.parse

filter_raw = "session='" + session_id + "'"
# quote() with safe="'" will encode = but preserve '
filter_enc = urllib.parse.quote(filter_raw, safe="'")
# Result: session%3D'4vxlpoq9c0rw12r'

url = f"{PB_URL}/api/collections/chat_messages/records?filter={filter_enc}&perPage=200"
# Use this URL string directly with httpx.get()
resp = await client.get(url, headers={"Authorization": token})
```

**Never use httpx `params=` dict for PocketBase filters** — it calls `urllib.parse.urlencode()` which encodes `'` as `%27`.

## httpx debugging reference

```python
# Tested — confirms the behavior
params = {'filter': "session='4vxlpoq9c0rw12r'"}
# httpx generates URL with %27 encoded quotes → 400

# Manual URL with quote(..., safe="'") → 200
```

## Other v0.23+ API changes

| Pre-v0.23 | v0.23+ |
|-----------|--------|
| `POST /api/admins/auth-with-password` | `POST /api/collections/_superusers/auth-with-password` |
| `"schema": [...]` in create | `"fields": [...]` in create |
| Auth type collections needed for user sessions | Base type with text userId field works fine |
