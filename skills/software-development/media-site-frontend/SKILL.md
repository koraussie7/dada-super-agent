---
name: media-site-frontend
description: >
  Build Next.js-powered media/entertainment/streaming sites with TMDB integration, Shadcn/ui, responsive dark theme, browse/search/detail architecture. Clone pattern from cineby.at - TMDB front-end only, Cloudflare-protected.
category: software-development
triggers:
  - Build a movie/TV/anime streaming site
  - Clone cineby.at or similar streaming site
  - TMDB-powered front-end for media content
  - Next.js media/entertainment website
  - Streaming site with browse/search/detail flow
  - Build a marketplace or e-commerce clone (shares Next.js stack)
  - Clone any full-stack Next.js site (media, shop, marketplace)
  - Any Next.js 15 + Prisma + Tailwind project
---

# Media Site Frontend — Skill

## User Communication Style (This User)
- **Language**: Korean (respond in Korean)
- **Tone**: Concise, direct, action-oriented — minimal explanation, maximum execution
- **Format**: Tables for structured data, bullet lists for steps, code blocks for solutions
- **Flow**: Present the plan briefly → ask "시작할까?" (shall we start?) → user says "그래" (ok) → execute
- **Avoid**: Long explanations, multiple alternatives without a recommendation, excessive tool diagnostics
- **Key pattern**: User shares their own plan/code → wants execution not critique

## When to Load
- User asks to build a movie/TV/anime streaming site
- Clone of cineby.at or similar TMDB-front-end pattern
- Any media/entertainment site with browse → detail → watch flow
- Next.js project with dark theme, media cards, infinite rows
- Marketplace/e-commerce clone with Next.js (same stack, different domain)
- Any full-stack Next.js 15 project requiring Prisma, auth, file upload

## Architecture (cineby.at Clone Pattern)

```
Front-end (Next.js) ──TMDB API──→ themoviedb.org
       │
       ├── Cloudflare (CDN + IP hiding)
       ├── No content hosting (legal shield)
       └── Player (separate domain/service)
```

**Key strategy**: Front-end only fetches metadata from TMDB. Video embeds come from a separate player domain. Zero media files on your server.

## Tech Stack

| Layer | Choice | Notes |
|-------|--------|-------|
| Framework | Next.js 15/16 App Router | SSR for SEO, ISR for content |
| CSS | Tailwind CSS v4 | Custom `@theme` block for dark palette |
| UI | Shadcn/ui (Radix) | Card, Select, Button, Badge, Sheet, Dialog, Carousel |
| State | TanStack Query | Server-state caching, staleTime 30min |
| Icons | Lucide React | Included with Shadcn |
| Search | Meilisearch (optional) | Or TMDB search API directly |
| DB | None needed (front-end only) | Or PostgreSQL + Redis for user features |
| Deploy | Docker + Nginx reverse proxy | PM2 or systemd for process mgmt |
| CDN | Cloudflare | Free plan enough, DNS-only or proxied |

## Setup Checklist

### 0. Prerequisite: Create ALL Route Pages (Critical!)

Before testing any card links, ensure these route pages exist. A common failure mode:
- Cards link to `/${mediaType}/${id}` (e.g., `/movie/123`, `/tv/276161`)
- If the route pages don't exist, clicking any card returns **404 "not found"** — not a broken image, but a missing page entirely.

**Required route structure in `src/app/`:**
```
src/app/
├── page.tsx              ← Home page (trending, popular sections)
├── tv/
│   └── [id]/
│       └── page.tsx      ← TV show detail page
├── movie/
│   └── [id]/
│       └── page.tsx      ← Movie detail page
├── search/
│   ├── page.tsx           ← Search wrapper (Suspense boundary)
│   └── SearchPage.tsx     ← Search client component
├── browse/
│   └── [type]/
│       ├── page.tsx       ← Browse server component
│       └── BrowseClient.tsx ← Browse client component
└── watch/
    └── [mediaType]/
        └── [id]/
            └── page.tsx   ← Player page (external embed)
```

⚠️ **If you see "not found" when clicking a card, check if `/movie/[id]/page.tsx` or `/tv/[id]/page.tsx` exists first.** This is more fundamental than image proxying.

**Templates for detail pages are available in this skill:** `templates/movie-detail-page.tsx` and `templates/tv-detail-page.tsx`. Copy them into the correct route directory.

### 1. Project Creation
```bash
npx create-next-app@latest my-site --typescript --tailwind --eslint --app --src-dir --import-alias "@/*" --use-npm
```

### 2. Shadcn/ui Setup
```bash
npx shadcn@latest init -d
npx shadcn@latest add button card input select command dialog dropdown-menu sheet badge scroll-area carousel -y
```

### 3. Additional Packages
```bash
npm install zustand @tanstack/react-query lucide-react
```

### 4. Environment
```
NEXT_PUBLIC_TMDB_KEY=your_tmdb_api_key
TMDB_KEY=your_tmdb_api_key
```

## Tailwind v4 + Shadcn Compatibility (Critical)

Next.js 15 ships Tailwind v4. Shadcn/ui uses v3 conventions. Fix with `@theme` block:

```css
@import "tailwindcss";

@theme {
  --color-background: hsl(0 0% 4%);
  --color-foreground: hsl(0 0% 95%);
  --color-card: hsl(0 0% 8%);
  --color-card-foreground: hsl(0 0% 95%);
  --color-primary: hsl(0 0% 100%);
  --color-primary-foreground: hsl(0 0% 4%);
  --color-secondary: hsl(0 0% 12%);
  --color-secondary-foreground: hsl(0 0% 90%);
  --color-muted: hsl(0 0% 12%);
  --color-muted-foreground: hsl(0 0% 60%);
  --color-border: hsl(0 0% 14%);
  --color-input: hsl(0 0% 14%);
  --color-ring: hsl(0 0% 80%);
  --color-destructive: hsl(0 84% 60%);
  --radius-xs: 0.25rem;
  --radius-sm: 0.375rem;
  --radius-md: 0.5rem;
  --radius-lg: 0.625rem;
  --radius-xl: 0.75rem;
}
```

**Key differences from Tailwind v3:**
- `@import "tailwindcss"` replaces `@tailwind base/components/utilities`
- `@theme` block replaces `@layer base { :root { ... } }`
- Use `--color-*` prefix for color tokens
- No `@apply border-border` in base layer
- Shadcn utility classes work when `--color-*` is set in `@theme`

## Critical: Next.js 15.2+ Async Params Pattern

Next.js 15.2+ made `params` and `searchParams` **Promises** that must be awaited. Forgetting this causes **silent build failures at runtime**:

```typescript
// ✅ CORRECT — params is Promise
interface Props {
  params: Promise<{ id: string }>
  searchParams: Promise<{ genre?: string; sort?: string; page?: string }>
}

export default async function Page({ params, searchParams }: Props) {
  const { id } = await params
  const sp = await searchParams
  // use sp.genre, sp.sort, etc.
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params  // ⚠️ Must await even here
  // ...
}
```

**This applies to ALL route pages**: movie/[id], tv/[id], browse/[type], watch/[mediaType]/[id], search. The `generateMetadata` function must also await params:

```typescript
export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params  // ← MUST await
  // fetch movie/show by id
  return { title: `${movie.title} - SiteName` }
}
```

### Browse Page: Server/Client Split (Required for useSearchParams)

Pages using `useSearchParams()` on the client MUST be wrapped in `<Suspense>` for static generation to work. The pattern is:

**Server component** (`page.tsx` — extracts params, delegates to client):
```tsx
import BrowseClient from './BrowseClient'

interface Props {
  params: Promise<{ type: string }>
  searchParams: Promise<{ genre?: string; sort?: string; page?: string }>
}

export default async function BrowsePage({ params, searchParams }: Props) {
  const { type } = await params
  const sp = await searchParams
  if (type !== 'movie' && type !== 'tv') return <div>Invalid type</div>
  return <BrowseClient type={type as 'movie' | 'tv'} genreId={sp.genre} sortBy={sp.sort} page={sp.page} />
}
```

**Client component** (`BrowseClient.tsx` — interactive filters, TanStack Query):
```tsx
'use client'
export default function BrowseClient({ type, genreId, sortBy, page }: Props) {
  const [selectedGenre, setSelectedGenre] = useState(genreId || 'all')
  // Select components, pagination, etc. — NO useSearchParams() needed here
}
```

### Search Page Suspense Pattern

```tsx
// src/app/search/page.tsx — wrapper (server component)
import { Suspense } from 'react'
import SearchPage from './SearchPage'
export default function Wrapper() {
  return <Suspense fallback={<Loading />}>
    <SearchPage />
  </Suspense>
}

// src/app/search/SearchPage.tsx — actual component ('use client')
'use client'
import { useSearchParams } from 'next/navigation'
export default function SearchPage() {
  const searchParams = useSearchParams()  // ✅ safe inside Suspense
}
```

## Known Shadcn Pitfalls (Next.js 15 + latest Shadcn)

1. **Select onValueChange typing**: Type is `(value: string | null, eventDetails) => void`, NOT `(value: string) => void`:
   ```tsx
   <Select onValueChange={(v) => { if (v !== null) setValue(v); }}>
   ```

2. **SheetTrigger**: No `asChild` prop in newer versions. Use className instead:
   ```tsx
   <SheetTrigger className="inline-flex items-center justify-center ...">
     <Menu className="w-5 h-5" />
   </SheetTrigger>
   ```

3. **useSearchParams Suspense (critical for static pages)**: Pages using `useSearchParams()` MUST be wrapped in `<Suspense>` or Next.js 15/16 build fails at static generation:
   ```tsx
   // src/app/search/page.tsx — wrapper (server component, NO 'use client')
   import { Suspense } from 'react'
   import SearchPage from './SearchPage'
   export default function Wrapper() {
     return <Suspense fallback={<div className="flex justify-center py-20"><Loader2 className="w-8 h-8 animate-spin" /></div>}>
       <SearchPage />
     </Suspense>
   }

   // src/app/search/SearchPage.tsx — actual component ('use client')
   'use client'
   import { useSearchParams } from 'next/navigation'
   export default function SearchPage() {
     const searchParams = useSearchParams()  // ✅ works inside Suspense
     // ... actual component logic
   }
   ```
   Without this, build fails with: `useSearchParams() should be wrapped in a suspense boundary`

4. **Build cache**: After fixing TS errors from Tailwind v4 migration, clear `.next`:
   ```bash
   rm -rf .next && npm run build
   ```

## TMDB API Integration

```typescript
const TMDB_KEY = process.env.NEXT_PUBLIC_TMDB_KEY || process.env.TMDB_KEY || ''
const TMDB_API_BASE = 'https://api.themoviedb.org/3'
const TMDB_IMAGE_BASE = 'https://image.tmdb.org/t/p'

async function tmdbFetch<T>(endpoint: string, params?: Record<string, string>): Promise<T> {
  const url = new URL(`${TMDB_API_BASE}${endpoint}`)
  url.searchParams.set('language', 'en-US')
  url.searchParams.set('api_key', TMDB_KEY)  // ⚠️ MUST use api_key param, NOT Bearer token!
  if (params) Object.entries(params).forEach(([k, v]) => url.searchParams.set(k, v))
  const res = await fetch(url.toString(), {
    headers: { 'accept': 'application/json' },
    next: { revalidate: 3600 }
  })
  if (!res.ok) throw new Error(`TMDB ${res.status}: ${res.statusText}`)
  return res.json()
}

export function tmdbPoster(path: string | null, size = 'w342'): string {
  if (!path) return '/placeholder-poster.svg'
  const direct = `${TMDB_IMAGE_BASE}/${size}${path}`
  // ⭐ Proxy at source — all poster images go through wsrv.nl automatically
  return `https://wsrv.nl/?url=${encodeURIComponent(direct)}&output=webp&q=80&n=-1`
}

export function tmdbBackdrop(path: string | null, size = 'w1280'): string {
  if (!path) return '/placeholder.png'
  return `${TMDB_IMAGE_BASE}/${size}${path}`
}
```

### 🔥 CRITICAL: TMDB Auth — api_key vs Bearer Token

TMDB v3 **read-only API keys** (40-character hex) work ONLY with `?api_key=` query parameter. They do NOT work with `Authorization: Bearer` header. The Bearer token format is for TMDB v4 access tokens (which start with `eyJ...`).

```typescript
// ✅ WORKS — api_key query parameter
url.searchParams.set('api_key', TMDB_KEY)

// ❌ FAILS — Bearer token (returns 7/Invalid API key)
headers: { 'Authorization': `Bearer ${TMDB_KEY}` }
```

**Key is `80a105246a197ef6bab4e728b52ec282`** (public TMDB v3 key, read-only). It gets inlined into the built JS chunks by Turbopack, so it's always available at runtime even if .env.local isn't loaded.

### Image Proxy with wsrv.nl (cineby pattern)

cineby.at proxies all TMDB images through `wsrv.nl` for automatic webp conversion, quality control, and bandwidth savings.

#### ⭐ Recommended: Proxy at Source (tmdb.ts level)

Embed the wsrv.nl proxy **directly inside the `tmdbPoster()` / `tmdbImage()` function** so every image in the app goes through the proxy automatically. This eliminates per-component inconsistency:

```typescript
export function tmdbPoster(path: string | null, size = 'w342'): string {
  if (!path) return '/placeholder.png'
  const direct = `https://image.tmdb.org/t/p/${size}${path}`
  return `https://wsrv.nl/?url=${encodeURIComponent(direct)}&output=webp&q=80&n=-1`
}

export function tmdbBackdrop(path: string | null, size = 'w1280'): string {
  if (!path) return '/placeholder.png'
  return `https://image.tmdb.org/t/p/${size}${path}`  // Backdrops can stay direct (typically full-width, proxy less critical)
}
```

**Why this matters**: If the proxy is applied at each call site (MediaCard.tsx, MovieDetail.tsx, etc.), it's easy to miss a component — leading to broken images on detail pages even though cards look fine.

#### Per-Component Wrapper (alternative — for selective proxying)

```typescript
const proxiedImage = poster.includes('image.tmdb.org')
  ? `https://wsrv.nl/?url=${encodeURIComponent(poster)}&output=webp&q=50&n=-1`
  : poster
```

| Parameter | Value | Effect |
|-----------|-------|--------|
| `url` | encoded TMDB image URL | Source image |
| `output` | `webp` | Convert to WebP (~60% size reduction) |
| `q` | `50-80` | Quality (50 for posters, 80 for hero backdrops) |
| `n` | `-1` | No upscaling |

wsrv.nl is free, fast (Cloudflare CDN), and works with all TMDB image paths.

**Endpoints needed:**
- `/trending/{media_type}/week` — trending
- `/movie/popular`, `/tv/popular` — popular
- `/movie/top_rated`, `/tv/top_rated` — top rated
- `/{type}/{id}?append_to_response=credits,videos,similar,recommendations` — detail
- `/discover/{type}` — filtered browse
- `/genre/{type}/list` — genres
- `/search/multi` — unified search

**Server-side parallel fetch pattern:**
```typescript
const results = await Promise.allSettled([ fn1(), fn2(), fn3() ])
const getData = (r: PromiseSettledResult<any>) =>
  r.status === 'fulfilled' ? r.value.results : []
```

## Core Streaming Site Patterns

### Grid-Based SectionRow (cineby pattern — responsive columns)

The modern streaming site pattern uses a CSS grid (not horizontal scroll) for movie cards, with responsive columns 2→6:

```tsx
'use client'

import Link from 'next/link'
import MediaCard from '@/components/common/MediaCard'

interface SectionRowProps {
  title: string
  items: any[]
  type?: 'movie' | 'tv'
  viewAll?: string
}

export default function SectionRow({ title, items, type, viewAll }: SectionRowProps) {
  if (!items || items.length === 0) return null

  return (
    <section className="mb-12 px-4">
      <div className="flex items-center justify-between gap-4 mb-5">
        <h2 className="text-2xl font-semibold text-white">{title}</h2>
        {viewAll && (
          <Link href={viewAll} className="text-sm text-white/40 hover:text-white/80 transition-colors font-medium">
            View all
          </Link>
        )}
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-3 md:gap-4">
        {items.slice(0, 18).map((item: any, i: number) => (
          <MediaCard key={item.id} item={item} type={type} rank={i < 10 ? i + 1 : undefined} />
        ))}
      </div>
    </section>
  )
}
```

| Breakpoint | Columns | Gap |
|-----------|---------|-----|
| Default | 2 | 0.75rem |
| sm (640px) | 3 | 0.75rem |
| md (768px) | 4 | 1rem |
| lg (1024px) | 5 | 1rem |
| xl (1280px) | 6 | 1rem |

### MediaCard — Cineby-Exact (with clip-path rank badge)

```tsx
'use client'

import Link from 'next/link'
import Image from 'next/image'
import { tmdbPoster } from '@/lib/tmdb'
import { Star } from 'lucide-react'

interface MediaCardProps {
  item: any
  type?: 'movie' | 'tv'
  rank?: number
}

export default function MediaCard({ item, type, rank }: MediaCardProps) {
  const mediaType = type || (item.media_type === 'tv' ? 'tv' : 'movie')
  const title = item.title || item.name
  const year = (item.release_date || item.first_air_date || '').slice(0, 4)
  const rating = (item.vote_average || 0).toFixed(1)
  const poster = tmdbPoster(item.poster_path)  // ✅ Proxy already baked into tmdbPoster()

  return (
    <Link href={`/${mediaType}/${item.id}`} className="block" aria-label={title}>
      <div className="relative aspect-[2/3] overflow-hidden rounded-[10px] bg-[rgb(11,15,20)]">
        <Image src={poster} alt={title} fill
          className="object-cover transition-transform duration-300 hover:scale-105"
          sizes="(max-width: 640px) 50vw, (max-width: 1024px) 25vw, 16vw"
          loading="lazy" decoding="async" />
        
        {/* Hover gradient overlay */}
        <div className="absolute inset-0 bg-gradient-to-b from-transparent via-transparent to-black/70
          opacity-0 hover:opacity-100 transition-opacity duration-300 z-[1]" />

        {/* ⚠️ Rank badge with exact clip-path (top-3 only) */}
        {rank !== undefined && rank <= 3 && (
          <div aria-hidden="true" className="absolute left-0 top-0 z-[5] flex flex-col items-center
            justify-center text-white font-bold overflow-hidden"
            style={{
              width: 30, height: 38, padding: '5px 2px 7px',
              clipPath: 'polygon(0px 0px, 100% 0px, 100% 100%, 50% 85%, 0px 100%)',
              background: 'var(--color-primary, #fff)',
              boxShadow: '0 4px 10px rgba(59,130,246,0.3)'
            }}>
            <span className="text-[9px] leading-tight">{rank}</span>
          </div>
        )}

        {/* Rating badge */}
        <div className="absolute top-2 right-2 z-10 rating-badge">
          <Star className="w-2.5 h-2.5 fill-yellow-400 text-yellow-400" />
          <span>{rating}</span>
        </div>

        {/* Title overlay on hover */}
        <div className="absolute bottom-0 left-0 right-0 p-3 z-[2]
          translate-y-2 opacity-0 hover:translate-y-0 hover:opacity-100 transition-all duration-300">
          <h3 className="text-xs font-semibold text-white leading-tight line-clamp-2">{title}</h3>
        </div>
      </div>
    </Link>
  )
}
```

### Horizontal Scroll SectionRow (legacy pattern — for carousel-style rows)

The traditional Netflix-style horizontal scroll row. Still useful for hero-like featured rows, but the grid pattern above is preferred for content sections.

### Browse Page: Server/Client Split Pattern

Next.js 15+ requires `useSearchParams()` inside `<Suspense>`. The browse page uses a server component for params extraction + a client component for interactive filtering:

```tsx
// src/app/browse/[type]/page.tsx — Server component (NO 'use client')
import BrowseClient from './BrowseClient'

interface Props {
  params: Promise<{ type: string }>
  searchParams: Promise<{ genre?: string; sort?: string; page?: string }>
}

export default async function BrowsePage({ params, searchParams }: Props) {
  const { type } = await params
  const sp = await searchParams
  if (type !== 'movie' && type !== 'tv') return <div className="text-center py-20">Invalid type</div>
  return <BrowseClient type={type as 'movie' | 'tv'} genreId={sp.genre} sortBy={sp.sort} page={sp.page} />
}

// src/app/browse/[type]/BrowseClient.tsx — Client component ('use client')
'use client'

import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'

export default function BrowseClient({ type, genreId, sortBy, page }: Props) {
  const [selectedGenre, setSelectedGenre] = useState(genreId || 'all')
  // ... interactive filter logic with Select components
}
```

## Component Architecture

```
components/
├── layout/         Header (nav + search), Footer (links + legal)
├── home/           HeroBanner (Swiper carousel), GenreRow
├── common/         MediaCard (cineby-exact), SectionRow (grid-based)
├── browse/         FilterBar, MediaGrid (BrowseClient)
├── detail/         MovieDetail, TVDetail, CastCarousel, SeasonsList
├── search/         SearchInput, SearchResults
├── player/         VideoPlayer (embed placeholder)
├── auth/           LoginForm, RegisterForm
└── user/           WatchHistory, Watchlist
```

## Deployment to Server

```bash
# Build
npm run build

# Run with PM2 (⚠️ pass env vars properly)
pm2 start npm --name "mysite" -- start -- -p 3005
pm2 save
pm2 startup

# ⚠️ PM2 + .env.local env vars: `pm2 start npm --name X -- start` does NOT
# load .env.local automatically! Next.js runtime needs NEXT_PUBLIC_* vars.
# Either (a) the env vars are inlined at build time (Turbopack does this),
# or (b) use --update-env flag, or (c) pass via ecosystem.config.js.
# If TMDB key is inlined in built chunks (.next/), it works without .env.local.

# Nginx reverse proxy
# /etc/nginx/sites-available/domain.com
server {
    listen 443 ssl;
    server_name domain.com;
    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
    }
}
```

## Known File Corruption Pitfall: SSH Warning in File Content

When using `read_file` / `patch` / `write_file` tools on a server where SSH warns about identity file permissions (`Warning: Identity file /root/.ssh/id_ed25519 not accessible: Permission denied.`), the warning line can get **written into source files**, breaking builds.

**Detection**: Build fails with error like:
```
Expected ';', '}' or <eof>
> 1 | Warning: Identity file /root/.ssh/id_ed25519 not accessible: Permission denied.
```

**Fix**: Remove the injected line from affected files:
```bash
sed -i '1s/^.*Warning: Identity file.*$//' /path/to/file
sed -i '/./,$!d' /path/to/file  # remove empty first line
```

**Prevention**: After any `read_file` that shows the SSH warning in its output, use `head -1` to verify the file isn't corrupted before building.
```
This site does not store any files on its server.
All content is provided by third-party services.
If you believe any material infringes copyright, contact dmca@domain.com
```

## Troubleshooting: Broken Images on Individual Pages

When images load fine on the home page grid (cards) but are **broken on individual movie/TV detail pages** (`/movie/[id]`, `/tv/[id]`):

### First: Check If the Page Exists at All

A "not found" / 404 error when clicking a card is **NOT** a broken image — it means the route page doesn't exist:

```bash
# Quick check on the server
ls -la /root/ontvkorea/src/app/movie/\[id\]/page.tsx 2>/dev/null
ls -la /root/ontvkorea/src/app/tv/\[id\]/page.tsx 2>/dev/null
```

If these files don't exist, create them from the templates in this skill. Fixing the image proxy won't help if the page isn't there.

### Common Causes

| Cause | Symptom | Fix |
|-------|---------|-----|
| **Detail page uses raw TMDB URLs** (no wsrv.nl proxy) | Images load slow or get CORS-blocked in some regions | Apply the same `wsrv.nl/?url=&output=webp&q=50&n=-1` wrapper to poster/backdrop on detail pages |
| **Missing `poster_path` or `backdrop_path`** | 404 image placeholder | Check TMDB API response with `append_to_response=...` — some items return null images. Add fallback placeholder. |
| **Wrong image size** | Tiny or stretched image | Use consistent sizes: `w500`/`w780` for detail, `w342`/`w185` for cards |
| **Server-side vs client-side rendering mismatch** | Images flash or don't load on SSR | Move `tmdbImage()` calls into the component, not during SSR hydration |
| **Cloudflare caching stale images** | Old broken image persists | Purge Cloudflare cache for the page or use cache-busting query param |

### Verification Steps (when terminal/server access works)

```bash
# 1. Check what images the detail page actually loads
curl -s https://ontvkorea.com/movie/{id} | grep -oP 'img[^>]+src="\K[^"]+' | head -10

# 2. Check if wsrv.nl is present in detail page HTML
curl -s https://ontvkorea.com/movie/{id} | grep -c 'wsrv.nl'

# 3. Compare card vs detail image URLs — cards should go through proxy, detail should too
curl -s https://ontvkorea.com | grep -oP 'wsrv\.nl[^"]+' | head -3
curl -s https://ontvkorea.com/movie/{id} | grep -oP 'wsrv\.nl[^"]+' | head -3

# 4. Check the detail page component source for TMDB image handling
grep -rn 'tmdbPoster\|tmdbBackdrop\|tmdbImage\|image\.tmdb\.org\|wsrv\.nl' \
  /root/ontvkorea/src/app/\[mediaType\]/\[id\]/page.tsx

# 5. Test the raw TMDB URL directly
curl -sI "https://image.tmdb.org/t/p/w780/xxxxx.jpg"
```

### Detail Page Image Pattern (use this consistently)

### Detail Page Templates

The skill includes ready-to-use detail page templates:

| Template | File | Features |
|----------|------|----------|
| Movie Detail | `templates/movie-detail-page.tsx` | Async `params` (Next.js 15.2+), `generateMetadata` for SEO, proxied poster, cast carousel, recommendations |
| TV Detail | `templates/tv-detail-page.tsx` | Async `params` + `generateMetadata`, plus seasons grid, all proxied images |

**Copy to project:**
```bash
cp /path/to/skill/templates/movie-detail-page.tsx /root/ontvkorea/src/app/movie/\\[id\\]/page.tsx
cp /path/to/skill/templates/tv-detail-page.tsx /root/ontvkorea/src/app/tv/\\[id\\]/page.tsx
```

#### ⭐ Best Practice: Proxy at Source (tmdbPoster/TMDB image function)

Embed the wsrv.nl proxy directly inside the image function in `tmdb.ts`. This ensures **every** component — card, hero, detail, cast, season — gets proxied images automatically:

```typescript
// tmdb.ts — single source of truth
export function tmdbPoster(path: string | null, size = 'w342'): string {
  if (!path) return '/placeholder.png'
  const direct = `https://image.tmdb.org/t/p/${size}${path}`
  // All poster images go through wsrv.nl automatically
  return `https://wsrv.nl/?url=${encodeURIComponent(direct)}&output=webp&q=80&n=-1`
}
```

Then all components just call `tmdbPoster(item.poster_path)` — no per-component proxy wrappers needed.

#### 🔍 Verification: Check the inconsistency

If images work on home page cards but break on detail pages, it's because:
1. Card components (MediaCard) → wrap TMDB URLs with wsrv.nl ✅
2. Detail pages (MovieDetail/TVDetail) → use raw TMDB URLs ❌

**Quick grep to find ALL raw TMDB URLs:**
```bash
grep -rn 'image\\.tmdb\\.org' src/
```

**Quick fix**: Change `tmdbPoster()` / image function to include wsrv.nl proxy at source level.

#### Fallback: Per-Component Wrapper

If you can't modify the shared function, apply this wrapper at every image-rendering site:

```typescript
function proxiedImage(url: string): string {
  return url.includes('image.tmdb.org')
    ? `https://wsrv.nl/?url=${encodeURIComponent(url)}&output=webp&q=50&n=-1`
    : url
}
```

Apply to all image-rendering components if not using proxy-at-source:
- ✅ `MediaCard.tsx` — poster
- ✅ `HeroBanner.tsx` — backdrop (for `<picture>` sources and `<Image>` fallback)
- ✅ `MovieDetail.tsx` / `TVDetail.tsx` — poster + backdrop headers
- ✅ `CastCard.tsx` — profile photos
- ✅ `SeasonsList.tsx` — season posters

**Quick fix**: `grep -rn 'image\.tmdb\.org' src/` to find ALL places that render raw TMDB URLs without the wsrv.nl wrapper, then add the proxy to each.

## References
- `references/cineby-clone-plan.md` — Full architecture analysis of cineby.at
- `references/user-preferences.md` — User's diagnostic-reporting patterns (Korean, image/404 triage)
- `references/ontvkorea-build.md` — Build session log and troubleshooting
- `references/cineby-design-system.md` — Exact CSS classes, colors, layout, glass effects, and hero/card patterns
- `references/playwright-css-extraction.md` — How to use Playwright to reverse-engineer site CSS
- `references/poster-proxy-fix.md` — How and why to proxy TMDB poster images through wsrv.nl
- `references/marketplace-design.md` — Full marketplace clone plan with 8 pages, Prisma models, USDT escrow

---

## Marketplace / E-Commerce Clone Patterns

### Shared Architecture with Media Sites
Same Next.js 15 + TypeScript + Tailwind stack applies. Key differences:

| Aspect | Media Site | Marketplace |
|--------|-----------|-------------|
| Data source | TMDB API (external) | Database (internal) |
| Auth | Optional | Required (NextAuth) |
| User roles | None | buyer / seller / admin |
| Images | Proxied (wsrv.nl) | Uploaded (R2/S3) |
| Transactions | None | Escrow (USDT TRC-20) |
| Real-time | Not needed | Chat (WebSocket) |

### Common Component Architecture for Marketplaces
```
components/
├── layout/         Header (logo, search, nav, auth), Footer
├── product/        ProductCard (grid), ProductDetail, ImageSlider
├── auth/           LoginForm, RegisterForm, SocialLogin
├── chat/           ChatRoom, MessageBubble, ProductLinkCard
├── checkout/       PaymentForm, EscrowStatus, WalletInput
├── user/           ProfileCard, TransactionHistory, SettingsForm
└── admin/          Dashboard, EscrowManager, UserManager
```

### Prisma Setup (Quick Start)
```bash
npx prisma init
# schema.prisma with models above
npx prisma db push
npx prisma generate
```

### Image Upload to R2
```typescript
// Use @aws-sdk/client-s3 with R2 endpoint
import { S3Client, PutObjectCommand } from '@aws-sdk/client-s3'
const s3 = new S3Client({
  region: 'auto',
  endpoint: `https://${ACCOUNT_ID}.r2.cloudflarestorage.com`,
  credentials: { accessKeyId: R2_ACCESS_KEY, secretAccessKey: R2_SECRET_KEY }
})

export async function uploadImage(file: File): Promise<string> {
  const key = `products/${crypto.randomUUID()}.webp`
  await s3.send(new PutObjectCommand({
    Bucket: R2_BUCKET, Key: key,
    Body: Buffer.from(await file.arrayBuffer()),
    ContentType: 'image/webp'
  }))
  return `https://${R2_PUBLIC_URL}/${key}`
}
```

## Templates
- `templates/movie-detail-page.tsx` — Full SSR movie detail page with TMDB API, cast, recommendations, proxied poster
- `templates/tv-detail-page.tsx` — Full SSR TV show detail page with TMDB API, cast, seasons, recommendations, proxied poster