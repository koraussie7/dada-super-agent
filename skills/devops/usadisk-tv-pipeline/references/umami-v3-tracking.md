# Umami v3.1.0 — Self-Hosted Tracking Troubleshooting

## Environment
- **Instance**: umami.privseai.com (110 server, Docker)
- **Image**: `ghcr.io/umami-software/umami:postgresql-latest` → Umami v3.1.0
- **Database**: PostgreSQL 15, Docker compose
- **Proxy**: Caddy → Cloudflare
- **Port**: 3002 (mapped from container port 3000)

## Symptom
Dashboard loads fine (login works), but all metrics show 0. No visitor data appears even after visiting tracked sites.

## Root Causes Found

### 1. Placeholder APP_SECRET
Original `docker-compose.yml` had `APP_SECRET: replace-me-with-a-random-string-2026` — literally the placeholder text. Umami v3 requires a proper random secret for session management.

**Fix:**
```bash
NEW_SECRET=$(openssl rand -hex 32)
sed -i "s|APP_SECRET: replace-me-with-a-random-string-2026|APP_SECRET: $NEW_SECRET|" docker-compose.yml
docker compose up -d --force-recreate umami
```

### 2. Stale Container / Prisma UUID Error
After upgrading to v3.1.0, the container showed:
```
Error [PrismaClientKnownRequestError]:
  driverAdapterError: Error [DriverAdapterError]: invalid input syntax for type uuid: "7"
```

**Fix:** Full container reset:
```bash
docker compose down
docker compose up -d
```
This clears the in-memory state. Database volume persists so no data loss.

### 3. curl vs fetch() Tracking Behavior
Umami v3 processes tracking differently depending on the HTTP client:

| Client | Response | Data Stored? |
|--------|----------|-------------|
| Browser `fetch()` | `{"beep":"boop"}` | ✅ Yes (async flush) |
| Node.js `http.request()` | Full JWT cache token | ✅ Yes |
| `curl` (any source) | `{"beep":"boop"}` | ❌ No |

The tracking IS working — it just can't be verified via curl. **Test with a real browser visit** instead.

### 4. `{"beep":"boop"}` Response Meaning
This is Umami v3's standard tracking response. It's not an error — it means:
- Request was received and parsed
- Data is queued for async batch processing
- Response is minimal to keep the payload small (used in `fetch(keepalive:true)`)

If data doesn't appear after browser visits, the issue is likely #1 or #2 above.

## Verification

```bash
# Check DB directly
docker exec umami-umami-db-1 psql -U umami -d umami -c 'SELECT count(*) FROM website_event;'

# Send a REAL tracking event (only via node http, not curl)
docker exec umami-umami-1 node -e "
const http = require('http');
const data = JSON.stringify({type:'event',payload:{website:'WEBSITE_UUID',url:'/',hostname:'example.com',language:'ko-KR',screen:'1920x1080',title:'Test'}});
const req = http.request({hostname:'localhost',port:3000,path:'/api/send',method:'POST',headers:{'Content-Type':'application/json','Content-Length':Buffer.byteLength(data)}}, res => {
  let body=''; res.on('data',c=>body+=c); res.on('end',()=>console.log('Response:',body));
});
req.write(data); req.end();
"
```

## Pitfalls
- Umami v3 uses Next.js 16 Server Actions — curl-based testing is unreliable
- The `{"beep":"boop"}` response from external requests goes through Caddy/Cloudflare — Cloudflare may cache this response
- Full container reset (`docker compose down && up`) does NOT lose database data (volume is on `./db`)
- There is NO separate worker/queue process in Umami v3 — data flushing happens in the main process
- `event_type` column defaults to `1` (pageview) — custom events may use different values
