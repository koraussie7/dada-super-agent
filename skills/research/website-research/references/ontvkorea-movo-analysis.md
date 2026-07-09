# ontvkorea.com (Movo) — SPA Shell Analysis Case Study

**Analyzed:** 2026-07-06  
**Method:** Scheduled cron job (site health check)

## Why This Was Notable

The site is a React SPA that presented as an empty shell via browser tool (bot detection). Standard `web_extract` failed (DuckDuckGo backend). Required curl + JS bundle inspection to determine the site's actual purpose.

## Multi-Tool Fallback Chain

1. `web_extract` → ❌ "search-only backend" error
2. `browser_navigate` → ⚠️ "Movo" title, 0 interactive elements, empty `<div id="root"></div>`
3. `curl -sI` → ✅ HTTP 200, fast (0.11s), no redirect
4. `dig +short` + `whois` → Cloudflare DNS, registered 2024-07-07, Spaceship registrar
5. `curl -sL | grep` → Found `/assets/index-DpLI2XNh.js` (546KB bundle)
6. `strings | grep -iE` on JS bundle → identified "Movo" app, TMDB API dependency, watchlist feature
7. Bundle content analysis → full feature inventory (see below)

## Feature Inventory (from JS bundle strings)

| Feature | Evidence |
|---------|----------|
| **App name** | `movo-watchlist` localStorage key |
| **Data source** | TMDB API (themoviedb.org) — `gT`, `vT`, `yT`, `bT` functions |
| **Provider logos** | Netflix, Prime Video, Disney+, Apple TV+, Hulu, Max, Paramount+ images |
| **Sections** | Trending Today, TOP 10 Today, Genre Browser, Korean Movies, Korean TV Shows |
| **Media types** | Movie + TV Series tabs |
| **User features** | Watchlist (localStorage), Search, Pagination, Detail pages, Cast display |
| **Framework** | React 19.1.0, React DOM, Vite bundler |
| **CSS** | Tailwind CSS 4.1.8, DM Sans + Bebas Neue fonts |
| **Bundle size** | JS: 546KB, CSS: ~300KB → full-featured app |

## Key Takeaways

- **Empty browser shell ≠ down site.** Always fall through to curl + JS analysis before reporting site unavailability.
- **`strings | grep` on a minified JS bundle is the quickest way to extract app semantics** when the site is a custom SPA (no CMS signatures to detect).
- **localStorage key names** (`movo-watchlist`) reveal user-facing feature names that aren't visible in the HTML.
- **Bundle size** is a reliable richness heuristic: 546KB React bundle = substantial app with multiple views and features.
- **TMDB-powered sites** typically have function names matching: `*T(mdb_id, media_type)` pattern for API calls.
