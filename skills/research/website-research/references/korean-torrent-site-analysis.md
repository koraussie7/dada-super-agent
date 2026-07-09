# Korean Torrent Site Traffic & Revenue Estimation

Benchmark patterns for estimating visitors and ad revenue on Korean torrent/file-sharing sites.

## Site Profile: 토렌트좋다 (TORRENTZOTA) Example

| Attribute | Value | Source |
|-----------|-------|--------|
| Category | Korean torrent aggregator | Browser visit |
| Content | Movies, K-dramas, variety shows, anime, Netflix, games, books | Browser visit (7 categories) |
| Analytics | Histats ID `4963582` via `js15_as.js` | `document.querySelectorAll('script')` — `_Hasync` push |
| Ad model | Direct-sold banners (728x90 leaderboard) + affiliate (pharma) | `ref=e4` sm-728 banner, "배너광고 문의_telegram" link |
| Static CDN | `static.tzstatic.top` | Image `src` attribute |
| Domain pattern | Rotating subdomain numbers (torrentzota185, 187, 96, 170…) | Multiple active mirrors |
| Post numbering | ~56,102 sequential IDs | Browser snapshot (post IDs visible in listing) |
| Page view counts | TOP10: 25K→4K (movies), 15K→3K (variety), 9.5K→5K (dramas) | Visible per-torrent view counters |
| Per-page items | 20 listings per category page | Browser navigation — pagination 1..N |

## Traffic Estimation from On-Site Signals

### Method 1: TOP10 View Count Extrapolation

Korean torrent sites display cumulative per-post view counts in sidebar TOP10 tables:

```
영화 TOP10:
  1. 내 이름은 My Name      25,468 views
  2. 훈련사 상영중 Wrangler  22,732 views
  …
 10. Michael 2160p           4,262 views
```

**Assumptions:**
- Top post views = ~25K over its lifetime (typically 1–7 days for fresh content)
- Bottom-of-TOP10 movies = ~4K views (represents typical non-featured content)
- Posts accumulate views across all mirrors (same post ID, shared database)
- Ratio of unique visitors to total views ≈ 30–50% (some users view multiple times, some via magnet links without viewing the page)

**Estimate:**
- Post IDs increase by ~200–400 per day (56K total posts, site age ~12–18 months → ~100–200 new posts/day)
- Each post page typically receives 500–5,000 unique views over its lifetime
- Daily unique visitors ≈ sum of daily new posts' view velocity × ~200 posts/day × ~500 avg views/post × 30% unique ratio ≈ **15,000–25,000 daily uniques**

### Method 2: Page View from Post Velocity

- Post IDs at time of visit: ~56,102
- If site has been active ~500 days: ~112 new posts/day
- Each post page: 1 pageview per visit (user finds torrent, clicks magnet link, leaves)
- Daily pageviews ≈ 15K–25K visitors × 3–5 pages/visit ≈ **60K–100K pageviews/day**

### Method 3: Ad Slot Valuation

- Banner slots visible: 2–3 (leaderboard 728x90 + sidebar + possibly pop-under)
- Korean torrent banner rates (direct-sold via Telegram): ₩300K–₩1,000K per slot per month
- Bundle estimate: 3–5 rotating clients × ₩500K avg = ₩1.5M–₩5M/month from banners alone
- Plus affiliate (Viagra, pharma, casino): typically ₩300K–₩1,000K/month

## Revenue Estimation

### Input Variables

| Variable | Korean Torrent Site Range | Source |
|----------|--------------------------|--------|
| Daily pageviews | 60K–100K | From TOP10 + post velocity |
| CPM (display ads) | $0.50–$1.50 | No AdSense (prohibited), low-quality ad networks |
| Display ad fill rate | 60–80% | Many ad networks reject torrent traffic |
| Ad units per page | 2–3 | Direct banners + possible pop-unders |
| Direct banner (monthly per slot) | ₩300K–₩1,000K | Market rate via Telegram inquiry |
| Affiliate revenue (monthly) | ₩300K–₩800K | Pharma/casino affiliates |

### Direct Banner Revenue (primary income)

With 3–5 banner slots × ₩500K avg = **₩1.5M–₩5M/month**

### CPM Display Revenue (secondary)

```
Daily pageviews: 80,000 (midpoint)
Ad impressions: 80,000 × 2 units × 70% fill = 112,000 daily
CPM: $0.80 (Korean torrent tier)
Daily display revenue: 112 × $0.80 = ~$90
Monthly display revenue: ~$2,700 (~₩3.5M)
```

### Estimated Total

| Component | Monthly KRW | Notes |
|-----------|:-----------:|-------|
| Direct banners | ₩1.5M–₩5M | Primary, stable income |
| CPM display ads | ₩2M–₩4M | Variable by traffic quality |
| Affiliate | ₩300K–₩800K | Pharma/casino commission |
| **Estimated total** | **₩4M–₩10M** | **($3K–$8K USD)** |

### CPM Depreciation Factors for Torrent Sites

1. **No AdSense** — Google bans torrent/copyright-infringing sites. Forces operators to low-CPM remnant networks or direct sales.
2. **Low-quality ad networks** — Pop-unders, auto-redirects, "오빠넷" style adult-adjacent networks. CPM rarely exceeds $1.50.
3. **Domain rotation** — Frequent domain changes (every mirror is a new subdomain/domain) reset trust metrics and break ad-network payout continuity.
4. **Korean CPM floor** — Korean display CPM is lower than US/EU ($2–$5 for standard Korean content vs $5–$15 for US). Torrent sites are at the bottom of Korean CPM.

## Detecting Korean Torrent Site Analytics

### Histats Detection

```javascript
// Check for Histats (most common Korean torrent analytics)
document.querySelectorAll('script').forEach(s => {
  if (s.innerHTML.includes('Histats')) console.log(s.innerHTML);
});
```

**Pattern:**
```javascript
var _Hasync= _Hasync|| [];
_Hasync.push(['Histats.start', '1,4963582,4,0,0,0,00010000']);
_Hasync.push(['Histats.fasi', '1']);
_Hasync.push(['Histats.track_hits', '']);
```

The account ID (`4963582` in this example) is the key — you can theoretically view public stats at `www.histats.com/viewstats/?act=1&uid=<ID>` but access is usually password-protected.

### Ad Network Detection

```javascript
// Count ad-related elements
document.querySelectorAll('iframe, ins, div[id*=ad], div[class*=ad], a[href*="ad"]').length;

// Check for pop-under triggers
document.querySelectorAll('a[target="_blank"], a[onclick*="window.open"]');

// Look for direct banner images with unusual CDN domains
Array.from(document.querySelectorAll('img')).filter(i => i.src && i.src.includes('static.'));
```

## Traffic Estimation Checklist for Korean Torrent Sites

```
□ Visible per-post view counters on listing pages? → extract TOP10 values
□ Post numbering visible? (sequential IDs like 56102) → estimate velocity
□ Analytics script visible? (Histats, Google Analytics, etc.)
□ Ad banners visible? (728x90 leaderboard, sidebar)
□ Ad sales contact visible? (Telegram, email)
□ Affiliate links visible? (pharma, casino, adult)
□ Multiple active domains/mirrors? (indicates broader reach)
□ Category structure? (movie/drama/variety → content breadth)
□ How many posts per page? × number of pages → total post inventory
```

## Notes

- Histats is the default analytics for Korean free sites — it's free and unfiltered (counts all traffic including bots).
- Domain rotation (torrentzota185 → 187 → 96 → 170) is a DDoS/blocking mitigation tactic. Each rotation costs 5–15% of returning visitors.
- Direct-sold banners via Telegram are the norm for Korean torrent sites because AdSense is unavailable.
- The "비아그라 직구" (Viagra direct purchase) affiliate link is a common addition — high commission, low regulation.
- Site registrars and hosting are typically offshore (Panama, Cloudflare proxied) with Korean-language content.
