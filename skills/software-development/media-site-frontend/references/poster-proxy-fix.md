# Poster Image Proxy Fix — ontvkorea.com

## Problem

Individual movie/TV detail pages (`/movie/[id]`, `/tv/[id]`) showed **broken poster images**, while home/grid card images worked fine.

## Root Cause

- `MediaCard.tsx` wrapped TMDB image URLs with `wsrv.nl` proxy ✅
- Detail page components (`MovieDetail.tsx`, `TVDetail.tsx`) used **raw TMDB URLs** (`image.tmdb.org`) ❌
- TMDB's `image.tmdb.org` CDN can be slow, blocked, or CORS-restricted in some regions

## Fix: Proxy at Source

Modified `tmdbPoster()` in `/src/lib/tmdb.ts` to embed the wsrv.nl proxy **at the function level**:

### Before (broken on detail pages)
```typescript
export function tmdbPoster(path: string | null, size = 'w342'): string {
  if (!path) return '/placeholder.png'
  return `https://image.tmdb.org/t/p/${size}${path}`
}
// Each component had to manually wrap with wsrv.nl — easy to miss
```

### After (works everywhere)
```typescript
export function tmdbPoster(path: string | null, size = 'w342'): string {
  if (!path) return '/placeholder.png'
  const direct = `https://image.tmdb.org/t/p/${size}${path}`
  return `https://wsrv.nl/?url=${encodeURIComponent(direct)}&output=webp&q=80&n=-1`
}
```

Now ALL poster images in the entire app (cards, hero, detail pages, cast, seasons) go through wsrv.nl automatically.

## Verification

```bash
# Check that detail page images go through wsrv.nl
curl -s https://ontvkorea.com/movie/{id} | grep -c 'wsrv.nl'

# Should return >0 for any individual movie page
```

## wsrv.nl Parameters Used

| Param | Value | Effect |
|-------|-------|--------|
| `url` | Encoded TMDB image URL | Source image |
| `output` | `webp` | ~60% size reduction |
| `q` | `80` (posters) / `50` (cards) | Quality level |
| `n` | `-1` | No upscaling |

Backdrop images (`tmdbBackdrop()`) were left pointing directly to TMDB — they're typically full-viewport and the proxy is less critical for them.
