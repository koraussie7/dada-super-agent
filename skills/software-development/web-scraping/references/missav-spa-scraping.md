# MissAV.ws SPA Scraping Session Notes

**Date**: 2026-06-22
**Source**: https://missav.ws/dm265/en

## Site characteristics

- **Framework**: Alpine.js SPA (Laravel backend)
- **Recommendation engine**: Recombee API (`api-missav.recombee.com`)
- **Content delivery**: DMCA proxy prefixes (`/dm265/`, `/dm13/`, etc.)
- **Video page URL pattern**: `https://missav.ws/{dm_prefix}/{lang}/{dvd_id}`
- **Lazy loading**: Video cards load on scroll, images use placeholder → data-src pattern
- **Language switching**: URLs like `/dm265/en`, `/dm265/ja`, `/dm265/ko`

## API endpoints observed in JS bundle

| Endpoint | Purpose |
|----------|---------|
| `/api/history` | Watch history (DELETE) |
| `/api/login` | Auth |
| `/api/register` | Registration |
| `/api/forget` | Password reset |
| `/recomms/items/{itemId}/items/` | Item-to-item recommendations (Recombee) |
| `/recomms/items/{itemId}/item-segments/` | Item segments (Recombee) |
| `/recomms/next/items/{recommId}` | Next items (Recombee) |
| `/recomms/users/{userId}/items/` | Personalized recommendations (Recombee) |
| `/search/users/{userId}/items/` | Search (Recombee) |

Direct API calls to missav.ws without proper cookies/tokens return: `{"message": "No query results for model [App\\Models\\Item]."}`

## Scraping approach that worked

Playwright (Python) with headless Chrome:

1. Navigate with `waitUntil: 'load'` (not `networkidle` — never resolves due to analytics/long-polling)
2. Wait 5s for JS to initialize and render initial content
3. Scroll in 400-500px increments with 500ms pauses (8-10 times to get ~50 items)
4. Use `page.evaluate()` with DOM queries in the browser context
5. Deduplicate by URL+alt text (many duplicate `<a>` wrappers in the DOM)

## Key selectors

The site has no semantic CSS classes (Tailwind-generated utility classes). Best approach: iterate all `<a>` tags, filter by presence of `<img>` inside, exclude logo/nav icons by checking `alt` text length and `src`.

## Filtering out non-video links

The homepage has many non-video links to filter:
- Language switchers (`/dm265/en`, `/dm265/cn`, etc.)
- Category pages (`/dm539/en/new`, `/dm297/en/today-hot`, etc.)
- Navigation links (`/en/actresses`, `/en/genres`, `/en/makers`)
- Ad content (webcam banners from go.myavlive.com)
- User pages (`/en/history`, `/en/saved`, `/en/vip`)
