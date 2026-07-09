# Cineby.at Clone Plan

## Site Overview
Cineby.at — free movie/TV/anime/live sports streaming site.  
Next.js SSR/SSG + Cloudflare + i18n + PWA + Watch Party + AI recommendations.

## Tech Stack (Observed)

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js (React) SSG/SSR |
| Hosting | Cloudflare (CDN + security) |
| Backend API | `backend.cineby.at/v1` (Go/Python) |
| WebSocket | `backend.cineby.at/v1/ws` (Watch Party) |
| Auth | `users.videasy.to` (external) |
| Video Player | Vidking Player (`vidking.net`) — embeddable |
| Image CDN | `wsrv.nl` (Weserv) — TMDB image proxy |
| Image Storage | `img.zorores.com`, `upload.cineby.at` |
| Fonts | Google Fonts (Inter, Instrument Serif) |
| Icons | Lucide React |
| CAPTCHA | Cloudflare Turnstile |
| Analytics | Rybbit Analytics |
| PWA | Manifest + Service Worker |
| i18n | 5 languages (en, pt, es, de, fr) |

## Pages
- `/` — Home (hero banner, trending, genre rows, provider rows)
- `/browse/movie`, `/browse/tv`, `/browse/anime` — filtered browsing
- `/movie/[id]`, `/tv/[id]` — detail pages
- `/watch/movie/[id]`, `/watch/tv/[id]` — video player
- `/search` — full-text search
- `/livestream` — live sports
- `/watchparty` — WebSocket co-watching
- `/history`, `/watchlist`, `/account` — user features
- `/4k` — 4K content section
- `/dmca` — legal page

## Home Page Sections
```
├── Hero Banner (large background + Play button)
├── Continue Watching (user progress)
├── For You (AI personalized)
├── Because You Watched [title]
├── Trending Today
├── Top Rated
├── TOP 10 Today
├── Only on Netflix / Disney / HBO / Apple+ / Paramount / Hulu / Amazon
├── Popular Movies
├── Popular TV Shows
└── Genres (Action, Comedy, Horror, Romance, Sci-Fi, Animation, Drama)
```

## Legal Strategy
- "Files not stored on server; links to third-party services only"
- DMCA policy required
- `robots.txt` to block AI crawlers
- Separate player domain = legal insulation

## Clone Phases

### Phase 1 (2 weeks): Foundation
- Next.js 15 App Router + Tailwind v4 + Shadcn/ui
- TMDB API integration
- Home page (hero, trending, rows)
- Browse with filters (genre, year, sort)
- Movie/TV detail pages
- Search page
- Nginx + PM2 deployment

### Phase 2 (2 weeks): Player
- HLS.js video player
- Multi-server/source management
- Subtitle system (SRT/VTT, OpenSubtitles)
- Season/episode navigation
- Player settings (quality, speed, audio)

### Phase 3 (1 week): Auth
- JWT registration/login
- Cloudflare Turnstile
- Watch history
- Watchlist
- Account settings

### Phase 4 (2 weeks): Advanced
- Watch Party (WebSocket)
- AI recommendations
- Live sports section
- 4K content section
- Download feature

### Phase 5 (1 week): Polish
- PWA (Service Worker + Manifest)
- i18n (5 languages)
- Image optimization
- SEO optimization
- Cloudflare deployment
- Lighthouse 90+

## Security Measures
- Cloudflare Rate Limiting + WAF
- Turnstile CAPTCHA
- DevTools detection (disable-devtool)
- JWT + Refresh Token
- bcrypt/argon2 password hashing
- CORS restriction

## External Services Dependencies
- TMDB API — content metadata (free)
- OpenSubtitles — subtitles
- Cloudflare — CDN + Turnstile (free plan)
- Weserv or Sharp — image optimization
