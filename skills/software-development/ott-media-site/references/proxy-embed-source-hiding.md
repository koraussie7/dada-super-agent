# Dailymotion Embed Proxy — Source Hiding (2026-05-26)

## Session Context

ontvkorea.com Dailymotion 연동작업 — 온티비코리아에 Dailymotion 영상을 임베드할 때, 사용자 브라우저에서 Dailymotion URL이 노출되지 않도록 프록시 처리.

## Architecture

```
User Browser
    │  <iframe src="/dm-embed/embed/video/xxx">
    ▼
FastAPI Proxy (port 8070)
    │  Fetches from www.dailymotion.com
    │  Rewrites all DM URLs → ontvkorea.com URLs
    ▼
Dailymotion Embed HTML (URLs rewritten)
```

## The Proxy Flow

1. User visits `/dm/play?tmdb_id=550` which renders `play.html`
2. `play.html` has `<iframe src="/dm-embed/embed/video/x8golal">` (NOT dailymotion.com)
3. FastAPI `/dm-embed/embed/video/{dm_id}` route:
   - Fetches `https://www.dailymotion.com/embed/video/x8golal` via httpx
   - **Must use `follow_redirects=True`** — DM returns 301 with empty body otherwise
   - Rewrites all URLs:
     - `https://geo.dailymotion.com/...` → `/dm-cdn/...`
     - `https://www.dailymotion.com/...` → `/dm-embed/...`
     - `www.dailymotion.com` → `ontvkorea.com`
     - `dailymotion.com` → `ontvkorea.com`
   - Returns modified HTML with proxy headers:
     - `Referrer-Policy: no-referrer`
     - `X-Frame-Options: SAMEORIGIN`
     - `X-Content-Type-Options: nosniff`

## Source Hiding Verification Script

```bash
curl -s "http://localhost:8070/dm-embed/embed/video/x8golal" | python3 -c "
import sys
body = sys.stdin.read()
print(f'Remaining dailymotion refs: {body.lower().count(\"dailymotion\")}')
print(f'Proxied CDN refs (/dm-cdn): {body.count(\"/dm-cdn\")}')
print(f'Proxied embed refs (/dm-embed): {body.count(\"/dm-embed\")}')
"
```

## Updated Template Patterns

### play.html iframe (source hidden):
```html
<iframe src="/dm-embed/embed/video/{{ dm_id }}?autoplay=1&ui-logo=false&queue-enable=false"
    allow="autoplay; fullscreen" allowfullscreen frameborder="0">
</iframe>
```

### watch.html iframe (source hidden):
```html
<iframe src="/dm-embed/embed/video/{{ dm_id }}?autoplay=1&ui-logo=false" ...></iframe>
```

## Caddy Config (Alternative Approach)

For simpler setups, Caddy can do the proxying without FastAPI involvement:

```caddy
handle_path /dm-embed/* {
    reverse_proxy https://www.dailymotion.com {
        header_up Host www.dailymotion.com
        header_up Referer https://www.dailymotion.com
    }
}
handle_path /dm-cdn/* {
    reverse_proxy https://geo.dailymotion.com {
        header_up Host geo.dailymotion.com
    }
}
```

## Pitfalls Encountered

| Issue | Symptom | Fix |
|-------|---------|-----|
| Missing redirect following | 200 OK but empty body | Add `follow_redirects=True` to httpx.AsyncClient |
| Flat dict key in Jinja2 | 500 on `/dm/browse` | Use `{{ v['owner.username'] }}` not `{{ v.owner.username }}` |
| Empty OAuth scope | Token works for search but not upload | Use user OAuth flow for upload |
| Nginx blocking Caddy | Caddy can't start on 80/443 | Stop nginx or use FastAPI proxy approach |
