# ontvkorea.com Build — Session Reference

## Overview
cineby.at clone deployed at `/root/ontvkorea/` on 225 server (185.55.243.225, Layer7 Germany).
Domain ontvkorea.com already points to this IP (DNS-only on Cloudflare).

## Tech Stack
- Next.js 16.2.9 (Turbopack)
- Tailwind CSS v4.3.1
- Shadcn/ui (Radix-based, latest)
- TypeScript strict mode

## Key Components Built

| Component | File | Notes |
|-----------|------|-------|
| Layout + Header | `src/components/layout/Header.tsx` | Nav, search, mobile sheet menu |
| Footer | `src/components/layout/Footer.tsx` | DMCA legal text |
| HeroBanner | `src/components/home/HeroBanner.tsx` | Gradient overlay, backdrop, action buttons |
| SectionRow | `src/components/common/SectionRow.tsx` | Horizontal scroll, 20 items, arrow controls |
| MediaCard | `src/components/common/MediaCard.tsx` | 2:3 aspect, rating/rank badges, hover scale |
| GenreRow | `src/components/home/GenreRow.tsx` | 12 genres, chip-style buttons |
| BrowseClient | `src/app/browse/\[type\]/BrowseClient.tsx` | Genre/sort filters, pagination |
| MovieDetail | `src/app/movie/[id]/page.tsx` | Backdrop hero, cast, similar/recs |
| TVDetail | `src/app/tv/[id]/page.tsx` | Seasons row, episodes, cast |
| SearchPage | `src/app/search/SearchPage.tsx` | Type tabs (All/Movies/TV), results grid |
| Watch page | `src/app/watch/[mediaType]/[id]/page.tsx` | Placeholder player + episode picker |

## TMDB Integration
- Client: `src/lib/tmdb.ts` — all endpoints with proper typing
- Types: `src/lib/types.ts` — TMDBMovie, TMDBTV, TMDBSearchResult, etc.
- API key in `.env.local` (NEXT_PUBLIC_TMDB_KEY)
- Key acquisition: TMDB account `koraussie@gmail.com` (password in Obsidian/memory)

## Build Troubleshooting Timeline

1. **Tailwind v4 CSS error**: `Cannot apply unknown utility class 'border-border'`
   → Fix: Replace `@tailwind base/components/utilities` with `@import "tailwindcss"` and use `@theme` block

2. **Shadcn Select onValueChange type**: `(value: string | null) => void` not `(value: string)`
   → Fix: Guard with `if (v !== null)` or use `handleX = (value: string | null) => {...}` with internal guard

3. **SheetTrigger asChild** not supported in latest Shadcn
   → Fix: Remove `asChild`, style the trigger directly via className

4. **useSearchParams Suspense error**: Build fails for static pages using useSearchParams
   → Fix: Split into server page.tsx wrapper + client SearchPage.tsx

5. **SSH identity warning** leaking into file content during write_file/patch
   → Issue: /root/.ssh/id_ed25519 has permission 600 but SSH still warns
   → Fix: Use sed/terminal to clean affected files, then use terminal heredocs for writes

## Pending Items
- Cloudflare proxying not yet enabled
- Player integration pending (currently shows placeholder)

## Session 2 — cineby UI Clone & TMDB Fix (2026-06-24)

### TMDB Auth Fix
**CRITICAL**: TMDB v3 API keys work ONLY with `?api_key=` query parameter, NOT `Authorization: Bearer`!
- Old code used Bearer token → returns error 7 "Invalid API key"
- Fix: `url.searchParams.set('api_key', TMDB_KEY)` — now works

### PM2 Env Vars
- TMDB key is inlined into built JS chunks by Turbopack at build time
- So `next start` works without .env.local at runtime
- PM2 command: `pm2 start npm --name ontvkorea -- start -- -p 3005`

### UI Changes (migrated to cineby.at exact design)

| Change | Old | New |
|--------|-----|-----|
| Background | `#0a0a0a` | `#05070a` (rgb(5,7,10)) |
| Header | Fixed, bg | Absolute, transparent, overlaid on hero |
| Hero | Single static | Swiper carousel, 10 slides, 6s auto-rotate |
| Cards | Horizontal scroll | 2-6 column responsive grid |
| Card hover | Scale only | Scale + gradient filter overlay + title appears |
| Images | Direct TMDB | wsrv.nl proxy (webp, q=50) |
| Section titles | Plain text | Gradient text |
| Glass effects | None | glass-card, glass-card-dark, glass-card-subtle |

### Key Design Patterns (cineby.at)

**Colors**: bg rgb(5,7,10), text rgb(238,241,246), font Inter
**Hero**: 80vh, uppercase title `font-black tracking-[-0.03em]`, Swiper carousel, vignette overlay
**Cards**: 2:3 aspect, hover: scale(1.03) + gradient filter overlay + title slides up
**Images**: `https://wsrv.nl/?url=<encoded_tmdb_url>&output=webp&q=50&n=-1`
**Grid**: `grid-cols-2 sm:3 md:4 lg:5 xl:6 gap-3 md:gap-4`
**Glass**: `rgba(255,255,255,0.05) + backdrop-blur(12px) + border-white/10`

### Infrastructure Update
- PM2 managed (restart + --update-env)
- Caddy reverse proxy on port 3005
- Server: 225 (Layer7 Germany), /root/ontvkorea/
