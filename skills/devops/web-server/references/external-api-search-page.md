# External API Search Page Pattern (e.g. GitHub OSS Search)

When creating a static HTML page that calls a third-party API directly from the browser (no backend proxy), use this pattern.

## Architecture

```
Browser ──fetch()──► GitHub REST API (api.github.com)
```

No backend proxy needed — the browser calls the API directly. This works for public APIs that support CORS.

## API Rate Limits

| API | Unauthenticated | Authenticated |
|-----|----------------|---------------|
| GitHub REST | 60 req/hour (by IP) | 5,000 req/hour (with token) |

For the OSS Search page, use no auth (public API). If the user hits rate limits, add a GitHub personal access token:

```javascript
const res = await fetch(url, {
    headers: {
        'Accept': 'application/vnd.github.v3+json',
        'Authorization': 'Bearer ghp_xxxx...'
    }
});
```

## Page Structure

```
├── Top bar (minimal) — brand + result count + settings gear
├── Search section (centered) — big input + Search button
├── Settings panel (hidden) — Language / Stars / Sort dropdowns
├── Results area — cards with repo info
└── Pagination — prev/next + page numbers
```

## Key Implementation Details

### Search Input (large, centered)

```html
<div class="search-wrap glass p-2 flex items-center gap-2 max-w-3xl mx-auto">
    <div class="flex-1 flex items-center gap-4 px-5">
        <i class="fas fa-search text-gray-500 text-lg"></i>
        <input id="search-input" type="text" placeholder="Search..."
            class="bg-transparent border-none outline-none flex-1 text-white text-lg md:text-xl py-4">
    </div>
    <button id="search-btn" class="bg-gradient-to-r from-[#3b82f6] to-[#2563eb] px-8 py-3.5 rounded-xl ...">
        Search
    </button>
</div>
```

### API Call

```javascript
async function doSearch(page = 1) {
    const url = `https://api.github.com/search/repositories?q=${query}&sort=${sort}&order=desc&per_page=20&page=${page}`;
    const res = await fetch(url, {
        headers: { 'Accept': 'application/vnd.github.v3+json' }
    });
    if (res.status === 403) { /* rate limited — show message */ }
    const data = await res.json();
    renderResults(data.items);
    renderPagination(data.total_count);
}
```

### Result Card

Each result is a clickable card linking to the repo. Show:
- Owner avatar + login
- Repo name (bold)
- Description (1-2 lines)
- Language (with color dot), Stars, Forks, last updated
- Topic tags (up to 4)
- Archived/Fork badges

### Settings Panel (hidden behind gear icon)

Use a dropdown/panel pattern with absolute positioning:

```html
<div id="settings-panel" class="absolute right-0 ... glass ... open/not">
    <h3>Filters</h3>
    <select id="lang-filter">...</select>
    <select id="stars-filter">...</select>
    <select id="sort-filter">...</select>
</div>
```

Toggle with:
```javascript
function toggleSettings() {
    document.getElementById('settings-panel').classList.toggle('open');
}
```

### Pagination

```javascript
function renderPagination(totalCount) {
    const totalPages = Math.min(Math.ceil(totalCount / 20), 100);
    // Show prev/next + up to 5 page numbers centered on current
}
```

## GitHub Search Query Syntax

| Pattern | Example | Effect |
|---------|---------|--------|
| `keyword` | `machine learning` | Search in name/description/readme |
| `language:LANG` | `language:python` | Filter by language |
| `stars:>N` | `stars:>1000` | Minimum stars |
| `topic:TOPIC` | `topic:ai` | Filter by topic |
| `user:NAME` | `user:torvalds` | Specific user repos |
| `repo:OWNER/NAME` | `repo:facebook/react` | Specific repo |

Combine with `+`: `machine+learning+language:python+stars:>1000`

## Error Handling

| HTTP Status | Meaning | UX |
|-------------|---------|-----|
| 200 | Success | Render results |
| 403 | Rate limited | Show reset time |
| 422 | Bad query | Show error message |
| Other | Network/server error | Show retry button |

## CSP Requirements

Add `connect-src 'self' https://api.github.com;` to allow `fetch()` to GitHub API.

If the page is deployed behind Caddy under a domain with CSP headers, update the site's `Content-Security-Policy` to include GitHub's API origin:

```caddy
header {
    Content-Security-Policy "... connect-src 'self' https://api.github.com ..."
}
```

**Failure mode without CSP update:** The `fetch()` call to `api.github.com` returns a CSP error in the browser console (`Refused to connect to 'https://api.github.com/...' because it violates the document's Content Security Policy`). The search appears to silently fail — no results, no rate limit message — while the page loads fine. Always verify CSP allows the external API domain before debugging other issues.

## Quick Tips

- **Ctrl+K / Cmd+K** keyboard shortcut to focus search input
- **Try links** — small text buttons below search for popular queries
- **Language color dots** — use a hardcoded map of language→hex colors (GitHub API doesn't return colors)
- **Format numbers** — 1.2K for 1200, 3.5M for 3,500,000
- **Time ago** — "2d ago", "3mo ago", "1y ago" - compute from `updated_at` field
