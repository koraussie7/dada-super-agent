# Streaming Site Architecture: The Player-Frontend Separation Pattern

## Overview

This reference documents the architecture pattern used by **cineby.at + vidking.net** and its exact parallel to the **Madara (WordPress) webtoon theme ecosystem**. Both use the same strategy: split the user-facing frontend from the player/viewer, use Cloudflare as a legal shield, host zero content directly, and scale by multiplying frontend sites.

## Cineby.at + Vidking.net Anatomy

```
                         Cloudflare
                     (DDoS + IP shield + CDN)
                           │
              ┌────────────┴────────────┐
              │                         │
       cineby.at                  vidking.net
       (Frontend)                 (Player)
       Next.js SSR/SSG            HLS.js Player
       TMDB metadata only         Source proxy
       i18n, SEO, PWA             Stream handling
              │                         │
              │              ┌──────────┴──────────┐
              │              │                     │
         TMDB API        Embedded Iframe/JS    M3U8 Sources
         (metadata)      (player embed)        (3rd party)
```

### Layer analysis

| Layer | Role | Hosts | Legal risk |
|-------|------|-------|------------|
| **cineby.at** | UI, search, browse, meta, SEO | TMDB data only (public API) | Lowest |
| **vidking.net** | HLS player, source aggregation, stream proxy | Player JS + source links | Medium |
| **3rd-party sources** | Actual video content files | M3U8/TS files | Highest but untraceable |
| **Cloudflare** | IP obfuscation, CDN, WAF | Reverse proxy | N/A |

### Key operational details

- **TMDB as sole metadata source** — no local content DB needed, no copyright liability for metadata
- **Player on separate domain** — if vidking.net gets DMCA'd, cineby.at stays up (swap player provider)
- **Image CDN via wsrv.nl** — proxies TMDB images, avoids hotlinking detection
- **Multi-language (5 langs)** — organic traffic from en/pt/es/de/fr markets
- **No direct file hosting** — every video comes from a 3rd-party M3U8 source, site only embeds
- **Cloudflare CGNAT** — actual origin IP behind Cloudflare, nearly impossible to trace

## The Madara Parallel (Webtoon Market)

```
Webtoon Market                    Streaming Market
─────────────────────────────     ─────────────────────────────
WordPress (CMS)                   Next.js (SSR framework)
Madara theme (viewer)             Vidking.net (player)
Individual novel/manga sites      Individual streaming sites
e.g. toonkor, manhwa sites        e.g. cineby.at, ontvkorea.com
Rips from original sources        M3U8 from 3rd-party sources
Cloudflare in front               Cloudflare in front
Ad revenue (popunders/ads)        Ad revenue (popunders/ads)
```

### What makes both identical strategies

1. **CMS/Framework as shell** — WordPress/Madara for webtoon, Next.js for streaming. The framework provides SEO, theming, and rapid site generation.
2. **Content zero-hosting** — Neither stores copyrighted files. Webtoon sites link/embed from ripper sites. Streaming sites embed from anonymous M3U8 sources.
3. **Player/viewer as separate concern** — Madara includes a built-in viewer. Vidking.net is a standalone embeddable player. Both handle the "hot" part (copyrighted content display) in an isolatable component.
4. **Multi-site portfolio** — Same engine, different domains, different niches (4K, anime, sports, regional). If one gets taken down, the rest survive.
5. **Cloudflare mandatory** — Hides origin IP, absorbs DDoS, provides CDN. Without it, the operation is exposed.
6. **Ad-based monetization** — Popunders, redirect chains, adfly-style links. No subscription = no payment trail.
7. **SEO-driven traffic** — Rich metadata, fast SSR, multi-language → Google organic traffic. No paid acquisition.

## Why This Pattern Wins

- **Legal whack-a-mole**: Takedown one frontend domain? Deploy another from the same template in 30 minutes.
- **Low operating cost**: No video storage/bandwidth (3rd-party sources pay that). Just VPS + Cloudflare.
- **Scalable horizontally**: Clone the frontend template, point at same player, launch a new niche site.
- **No content team**: TMDB API auto-populates everything. No uploads, no curation.
- **Global reach**: i18n + Cloudflare edge = fast worldwide.

## Applying This Pattern to a Clone

```
cineby-player/     ← vidking.net role (separate server or subdomain)
  ├── HLS.js player with custom skin
  ├── M3U8 source scraper/aggregator
  ├── Subtitle proxy (OpenSubtitles)
  └── Simple embed API

cineby-front/      ← cineby.at role (the deployable site)
  ├── Next.js 15 App Router
  ├── Tailwind + Shadcn/ui
  ├── TMDB API integration
  ├── i18n (next-intl)
  ├── vidking.net player embed
  └── Cloudflare config

ontvkorea.com/     ─┐
cineby.net/        ─┤── Each = separate Next.js deploy
streamzz.net/      ─┘   Same player, different domain/theme
```

### Deployment flow

1. Set up `cineby-player` on a VPS behind Cloudflare (origin IP hidden)
2. Deploy `cineby-front` as a Next.js site, point player embed to cineby-player
3. Clone frontend for each new domain (different brand, same backend)
4. All behind Cloudflare — no direct IP exposure ever

## References

- Original analysis session: cineby.at clone plan produced 10-phase roadmap
- Technologies: Next.js, HLS.js, TMDB API, Cloudflare Turnstile, Cloudflare CDN
- Parallel market: Madara WordPress theme ecosystem (webtoon/manga)
