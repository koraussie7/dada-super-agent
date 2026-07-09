# Umami Analytics Troubleshooting

Umami (v3.1.0, Next.js 16) running on the **110 server** (185.55.240.110) behind Caddy reverse proxy on 225 server.

## Quick Reference

| Item | Value |
|------|-------|
| URL | `https://umami.privseai.com` |
| Admin | admin / umami |
| Website ID | `7d3644bc-76f6-4a32-9e23-fc1e881d5980` |
| Backend | 185.55.240.110:3002 (Docker) |
| DB | PostgreSQL 15 (Docker, container: umami-umami-db-1) |
| Tracking script | `<script defer src="https://umami.privseai.com/script.js" data-website-id="7d3644bc-..."></script>` |
| Install method | Docker Compose on 110 server |

## Symptom: Dashboard Shows 0 Visitors/Views

### Step 1: Check the Time Range

Umami defaults to **"Last 24 hours"**. If the last recorded visit was >24h ago (common for low-traffic sites), everything shows 0.

**Fix:** Click the time range selector in the top-right and choose a wider range ("Last 7 days", "Last 30 days", "All time").

### Step 2: Verify Tracking Script Is Loaded

```bash
# Check the page source
curl -s https://privseai.com/about 2>/dev/null | grep -o 'umami\.privseai\.com'
# Should return: umami.privseai.com

# Check the script.js is accessible
curl -s -o /dev/null -w "HTTP %{http_code} Size: %{size_download}" https://umami.privseai.com/script.js
# Should return: 200 with non-zero size
```

The tracking script on privseai.com is injected via HAML template at `/root/mastodon/custom/views/layouts/application.html.haml` (line ~44).

### Step 3: Verify Server-Side API Works

```bash
# Log in and get token
TOKEN=$(curl -s https://umami.privseai.com/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"umami"}' | python3 -c "import sys,json; print(json.load(sys.stdin).get('token',''))")

# Query stats for last 30 days
NOW=$(date +%s%3N)
MONTH_AGO=$((NOW - 2592000000))
curl -s "https://umami.privseai.com/api/websites/<WEBSITE_ID>/stats?startAt=${MONTH_AGO}&endAt=${NOW}" \
  -H "Authorization: Bearer $TOKEN"
# Expected: {"pageviews":N,"visitors":N,...}
```

### Step 4: Test `/api/send` Directly (Send a Test Event)

Umami v3.1.0 requires `type: "event"` with `event_name: "pageview"` (NOT `type: "pageview"` which was an older format):

```bash
curl -s -X POST "https://umami.privseai.com/api/send" \
  -H "Content-Type: application/json" \
  -H "Origin: https://privseai.com" \
  -d '{"type":"event","payload":{"hostname":"privseai.com","language":"ko-KR","referrer":"","screen":"1920x1080","title":"Test","url":"/test","website":"<WEBSITE_ID>","event_name":"pageview"}}'
# Expected: {"beep":"boop"}  ← success response
```

### Step 5: Check DB Directly (via SSH)

```bash
ssh -p 2222 root@185.55.240.110
docker exec umami-umami-db-1 psql -U umami

# Check website
SELECT website_id::text, name, domain FROM website;

# Check sessions
SELECT count(*) FROM session;
SELECT website_id::text, count(*) FROM session GROUP BY website_id;

# Check events (table is "website_event", not "event")
SELECT count(*) FROM website_event;
SELECT created_at::text, url_path, event_name FROM website_event ORDER BY created_at DESC LIMIT 10;
```

Schema for `website_event`:
- url_path (NOT `url`)
- event_name
- created_at (timestamp)
- website_id (uuid, NOT `id`)

### Step 6: Fix Next.js Server Action Cache Issues

The most common cause of "API returns success but dashboard shows 0" is Umami's Next.js Server Action cache getting out of sync. Logs show:

```
Error: Failed to find Server Action "x"
PrismaClientKnownRequestError: Invalid input syntax for type uuid: "7"
```

**Fix:** Restart the Umami container:

```bash
docker restart umami-umami-1
```

Wait ~5 seconds, then verify:

```bash
docker logs umami-umami-1 --tail 5
# Should show: ✓ Ready in 0ms  (no Server Action errors)
```

## Infrastructure

- Umami is proxied through Caddy on the 225 server → 110 server
- Caddy config: `/etc/caddy/Caddyfile.umami`
  ```caddy
  umami.privseai.com {
      tls admin@privseai.com
      header {
          Strict-Transport-Security "max-age=31536000; includeSubDomains"
          X-Content-Type-Options "nosniff"
      }
      reverse_proxy http://185.55.240.110:3002 {
          transport http {
              read_timeout 30s
              write_timeout 30s
          }
      }
  }
  ```
- The 110 server is accessible via SSH on port 2222 (NOT 22)
- Umami container: `ghcr.io/umami-software/umami:postgresql-latest`
- DB container: `postgres:15-alpine`

## Known Issues

- **Server Action "x" errors** — Next.js 16.2.4 Server Action cache inconsistency after container restart. Full restart resolves.
- **Default time range** — Defaults to "Last 24 hours". For low-traffic sites (<1 visit/day), always instruct users to change to wider range.
- **Tracking must match API version** — Umami v3+ uses `type:"event"` with `event_name:"pageview"`. Older Umami versions used `type:"pageview"`.
- **CORS** — CORS is handled by Umami itself (returns `access-control-allow-origin: *`). No additional Caddy config needed.
