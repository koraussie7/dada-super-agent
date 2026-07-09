---
name: website-research
description: Research any public website — visit status, traffic data, estimated ad revenue. Systematic methodology using search, whois, browser, and analytics sources.
---

# Website Traffic & Revenue Research

Research a website's status, audience, traffic, and revenue using public data sources.

## When to Use

User asks to "check site information", "visit status", "estimated traffic/revenue/ad income" for any public website URL. Works for any site with measurable web traffic.

## 🎯 Trigger Resolution: 코드분석 vs 일반 분석 (Korean User Preference)

Korean users distinguish sharply between **코드분석** (code/tech analysis) and general business analysis. When the user says any of:

| User says | Meaning | Priority |
|-----------|---------|----------|
| `코드분석`, `사이트 코드분석`, `기술 분석`, `어떤 기술 쓰는지` | **Tech stack only** — CMS, plugins, theme, hosting, CDN, JS libs, HTTP headers | Start with **Layer 1b** (Tech Stack Fingerprinting) immediately |
| `분석하다`, `사이트 분석`, `정보`, `리뷰` | Full business/legal/risk analysis | Start with Layer 1 → 2 → 3 → 4 |
| `소스코드`, `JS 분석`, `API 분석`, `백엔드` | Deep code reverse-engineering | Use **Technique 7: Next.js SPA API Discovery**, **Technique 8: SPA Shell Analysis**, or browser_console JS extraction |

**CRITICAL:** Never lead with business/legal analysis when the user requested `코드분석`. That wastes their time and communicates the wrong priority. For `코드분석`, report tech stack findings (CMS + version, theme + version, plugins, page builder, CDN, hosting, JS framework) first with zero business commentary. Only offer further business/legal analysis if they ask for it.

The full "Comprehensive Business & Legal Risk Analysis" (Layers 1-4 below) is a SEPARATE deliverable for when the user specifically wants due diligence, investment review, or "이 사이트 믿을만한가" (is this site trustworthy?) — not for `코드분석` requests.

## Methodology

### Step 1: Quick health check

Run a multi-probe health check covering HTTP, DNS, SSL, and content availability:

```bash
# 1) HTTP status, effective URL (handles redirects), response time
curl -sI -o /dev/null -w "HTTP %{http_code}, URL: %{url_effective}, Time: %{time_total}s" --connect-timeout 15 https://example.com

# 2) Full response with size + content-type
curl -sL -o /dev/null -w "HTTP %{http_code}, Size: %{size_download} bytes, Content-Type: %{content_type}" --connect-timeout 15 https://example.com

# 3) Grab HTML body for inspection (first 2KB)
curl -sL --connect-timeout 15 -o /tmp/site_check.html -w "Status: %{http_code}, Size: %{size_download}b, Time: %{time_total}s" https://example.com
head -c 2000 /tmp/site_check.html
```

```bash
# 4) DNS resolution
dig +short example.com A

# 5) SSL certificate validity dates + issuer
echo | openssl s_client -servername example.com -connect example.com:443 2>/dev/null | openssl x509 -noout -dates -issuer -subject 2>/dev/null

# 6) www subdomain check
curl -sI -o /dev/null -w "HTTP %{http_code}" --connect-timeout 15 https://www.example.com
```

```bash
# 7) Subpage sampling (test key paths)
curl -sL -o /dev/null -w "HTTP %{http_code}" --connect-timeout 10 https://example.com/movies
curl -sL -o /dev/null -w "HTTP %{http_code}" --connect-timeout 10 https://example.com/about

# 8) For SPA sites (React shell), check JS bundle accessibility
JS_URL=$(curl -sL https://example.com | grep -oE 'src="[^"]*\.js[^"]*"' | head -1 | sed 's/src="//;s/"//')
curl -sL -o /dev/null -w "JS Bundle: HTTP %{http_code}, Size: %{size_download} bytes" --connect-timeout 10 "https://example.com$JS_URL"
```

Check: HTTP status (expect 200/301/302), redirect chain, DNS resolution, SSL expiry dates, response time (< 1s is healthy), content-type. If blocked or returns 403/404/5xx, report immediately with the specific error code and which probe failed.

### Step 2: Whois lookup
```
whois example.com 2>/dev/null | head -20
```
Gather: registrar, creation/expiry date, registrant country, privacy protection status.

### Step 3: Web search for traffic stats
Query patterns (try each):
```
"{domain}" traffic monthly visitors {year}
"{domain}" similarweb OR semrush
"{domain}" "monthly visits" OR "monthly users"
"{domain}" estimated revenue OR adsense
```
Run 2-3 parallel searches with different query formulations.

### Step 4: Browser site visit
Navigate to the live site to:
- Confirm it's online and what kind of site it is
- Check ad density: `document.querySelectorAll('iframe, ins[class*=ads], div[id*=ad], div[class*=ad]').length` via `browser_console`
- Note language, content type, category

### Step 5: Analytics sources
Try these in order:
1. **Similarweb** (`similarweb.com/website/{domain}/`) — monthly visits, rank, geography, engagement. May be blocked by CloudFront; if so, note it.
2. **ExpandedRamblings / ElectroIQ** — often has compiled statistics for major sites
3. **Scamadviser** — domain trust check
4. **Wikipedia** — for well-known companies, often has user/employee counts

### Step 6: Revenue estimation

Use a table format for estimates, noting all assumptions:

| Variable | Source / Basis |
|----------|---------------|
| Monthly visits | Similarweb or cross-verified from multiple sources |
| Pages per visit | Typical range: 1.5 (news) ~ 8 (streaming) |
| CPM range | Varies by site type: |
| | Premium content/social video: $5–$15 |
| | Niche/piracy/streaming: $0.50–$2.00 |
| | News/aggregator: $2–$5 |
| RPM (revenue per 1K pageviews) | Typically 30-60% of CPM |
| Ad density multiplier | More ad slots = higher total RPM |

**Formula:**
```
Monthly Revenue ≈ (Monthly Visits × Pages/Visit × RPM) / 1000
Annual Revenue ≈ Monthly Revenue × 12
```

## Bonus: Multi-Language / Localization Support Research

When users ask about a platform's multi-language capabilities (e.g., "check multi-language support in DM platform"):

### What to Check
| Layer | Research Method |
|-------|----------------|
| **UI/Interface languages** | Visit site → check footer Language/Location selector → browser_console to extract options |
| **Localized versions** | Search `"{domain}" localized OR language versions` — Wikipedia often lists this for major platforms |
| **Subtitle/Caption support** | Search `"{domain}" subtitles OR captions OR AI subtitles supported languages` → check the Help Center / FAQ |
| **Content metadata i18n** | Browser visit → check if video titles/descriptions appear in multiple languages |
| **Countries served** | Check footer + Wikipedia + Similarweb country breakdown |

### Where to Find the Data
1. **Help Center / FAQ**: `faq.{domain}/hc/en-us` or `help.{domain}` — most platforms document language support here
2. **Wikipedia**: Often has "Available in" field in the sidebar infobox listing number of languages
3. **Site footer**: Scroll to bottom → look for "Language", "Location", "Region" selectors
4. **Developer docs**: `developers.{domain}` or `{domain}/api` — API docs often list supported languages
5. **Browser_console probes**:
   ```js
   // Count detected language options
   document.querySelectorAll('[class*=language] option, [class*=lang] option').length
   // Check HTML lang attribute
   document.documentElement.lang
   // Check available locales from scripts
   JSON.parse(document.querySelector('[type*=locale]')?.textContent || '{}')
   ```

### Presentation
Use a grid or table showing: feature tier → number of languages → details. Call out what's free vs paid (e.g., Dailymotion AI subtitles: 47 langs free; auto-translate: 140+ langs Premium-only).

## Video / Media Storage Estimation

When asked to estimate storage requirements for videos on a site (e.g., "이 사이트 동영상 다운로드하면 용량 얼마?"), use this methodology:

### Data Collection Steps

1. **Count total videos** on the page:
   - Use `browser_console(expression='document.querySelectorAll("img").length')` as proxy for thumbnail count
   - Iteratively click "Load more" buttons and scroll down, re-counting until stable
   - Note: `querySelectorAll('a[href*="/dm/"]')` may return 0 even when snapshots show links — use `img` count as fallback heuristic

2. **Estimate average video length**:
   - Scan visible duration labels in the snapshot (e.g., "2:35:35", "1:11:14")
   - Common averages by content type:
     - Short JAV/AV clips: 1.5–2 hours
     - Social media (YouTube Shorts/TikTok): 30–60 seconds
     - TV dramas (K-drama/J-drama): 45–75 minutes per episode
     - Movies: 1.5–2.5 hours

3. **Apply bitrate-per-resolution table**:

| Resolution | GB/hour (typical) | Notes |
|-----------|:-----------------:|-------|
| 240p | 0.15–0.3 | Low quality, mobile optimized |
| 360p | 0.3–0.7 | Standard mobile |
| 480p (SD) | 0.7–1.5 | DVD quality |
| 720p (HD) | 1.0–2.0 | 1.5 GB/h is a safe middle estimate |
| 1080p (Full HD) | 2.0–4.0 | 3 GB/h is a safe middle estimate |
| 4K (2160p) | 6.0–15.0 | Highly variable by codec |

### Formula

```
Per-video size = avg_length_hours × GB_per_hour_for_target_resolution
Total storage   = video_count × per_video_size
```

### Example

```
Question: "720p로 10만개면?"
  2.25 GB/video × 100,000 = 225,000 GB = 225 TB
```

### Presentation Format

Show the estimate as a compact table with all assumptions labeled:

| Variable | Value | Reason |
|----------|-------|--------|
| Video count | N | Counted from page / user-supplied |
| Avg length | X hours | Scanned from visible durations |
| Resolution | 720p/1080p/etc | User-specified or guessed |
| GB/hour | Y | Mid-estimate from bitrate table |
| Per-video | Z GB | length × bitrate |
| **Total** | **W TB** | count × per-video |

> ⚠️ Always note: "This is an estimate — actual size varies by codec (H.264 vs H.265 vs AV1), variable bitrate, and audio track count."

## Content Vertical / Category Revenue Estimation

When asked to estimate revenue for a specific content vertical (e.g., "Korean content revenue"):

### Approach
1. Determine the vertical's share of total platform traffic:
   - Search keyword/trend volume for related queries (Semrush data)
   - Country-level traffic distribution from Similarweb
   - Content category browsing on the platform itself
2. Apply the vertical's share to total platform revenue
3. Adjust for lower/higher CPM in that vertical:
   - **Premium licensed content** (movies, sports): higher CPM ($8–$15)
   - **UGC / fan uploads**: lower CPM ($1–$3) — may even be demonetized
   - **Pirated content**: lowest CPM ($0.30–$1.50) — aggressive ad formats but poor rates
   - **Music videos**: moderate CPM ($3–$6) — shared with rights holders

### Formula
```
Vertical Revenue ≈ Total Platform Revenue × Traffic Share × CPM Adjustment
```

### Presentation
Provide 3 scenarios (conservative / neutral / optimistic) with clear assumptions. Note that many verticals (especially pirated K-dramas) may produce minimal actual revenue due to Content ID claims and rights-holder monetization.

## Comprehensive Business & Legal Risk Analysis

When asked to analyze a website's business model, legal structure, regulatory exposure, or credibility (beyond traffic/revenue), use a multi-layer approach.

### Multi-Layer Analysis Framework

| Layer | Tooling | What to Extract |
|-------|---------|-----------------|
| **Homepage (Layer 1)** | `browser_navigate` + `browser_snapshot` | Value prop, self-reported stats, services, tech stack hints |
| **Background (Layer 2)** | `web_search` (multiple query angles) | News coverage, reviews, regulatory actions, community discussions |
| **Legal Docs (Layer 3)** | `browser_navigate` (T&C, Privacy, AML pages) + `browser_console` | Governing law, jurisdiction, regulator identity, AML/KYC framework, liability limits |
| **Verification (Layer 4)** | `web_search` + direct source checks | Cross-check claims (exchange listings, partnerships, team backgrounds) |

### Layer 1: Homepage Signal Extraction

Navigate to the site and capture:
- Value proposition / tagline (what problem do they claim to solve)
- Self-reported metrics (users, assets under management, transaction volume) — label these as self-reported
- Services/products offered (categorize by type: banking, crypto, lending, etc.)
- Technology stack hints (blockchain platforms, payment providers)
- Key calls-to-action (Open Account, Login, etc. — indicates onboarding flow)

### Layer 1b: Tech Stack Fingerprinting (browser_console + curl)

After the initial navigate, run code-level extraction to identify CMS, framework, and hosting:

```javascript
// 1) Meta tags — CMS/tech detection
const meta = Array.from(document.querySelectorAll('meta'))
  .map(m => m.outerHTML).join('\n');
// Look for: generator (WordPress, Ghost, etc.), 
// elementor, framework version hints

// 2) Script sources — detect framework/build tool
const scripts = Array.from(document.querySelectorAll('script'))
  .filter(s => s.src)
  .map(s => s.src);
// Look for: _next/static (Next.js), wp-content (WordPress),
// __NUXT__ (Nuxt), static/js (CRA), vendor chunks

// 3) CSS links — detect page builder / theme
const styles = Array.from(document.querySelectorAll('link[rel="stylesheet"]'))
  .map(s => s.href);
// Look for: elementor, divi, beaver-builder, tailwind, bootstrap

// 4) Identify all WordPress plugins used
const html = document.documentElement.innerHTML;
const pluginNames = [...new Set(
  html.match(/\/wp-content\/plugins\/([^\/"\?]+)/g)
    ?.map(p => p.split('/')[3]) || []
)];

// 5) Custom/nonstandard directories
// e.g. /.cloud/, /assets/, /api/, /graphql
```

Then validate hosting via HTTP headers:
```bash
curl -sI https://example.com/ | grep -iE "(x-powered-by|server|cf-ray|ec-cdn|fly-|x-vercel)"
```

**Header fingerprints by host:**
| Header pattern | Hosting |
|----------------|---------|
| `x-powered-by: Elementor Cloud` + `ec-cdn-*`, `ec-coldstart`, `ec-source` | Elementor Cloud (WordPress managed). Additional `ec-cdn-status` shows `dynamic`/`static`; `ec-cdn-status-reason` explains cache decisions; `ec-coldstart` set means a cache miss. |
| `server: cloudflare` + `cf-ray` | Cloudflare proxied (any backend) |
| `x-vercel-id` | Vercel |
| `fly-*` headers | Fly.io |
| `x-powered-by: Vercel` or `x-vercel-deployment-url` | Next.js on Vercel |
| `x-powered-by: Express` + no CMS meta | Node.js/Express custom app |
| `x-served-by` or `x-cache-hdr` | Pantheon (WordPress managed) |

If the site runs WordPress, check REST API availability:
```bash
curl -s "https://example.com/wp-json/wp/v2/pages?per_page=1" | head -200
# If 200, the API is public — probe for page/post content without auth
```

**Full page enumeration (all slugs, statuses, titles at once):**
```bash
curl -s "https://example.com/wp-json/wp/v2/pages?per_page=100" | python3 -c "
import json,sys
data = json.load(sys.stdin)
for p in data:
    print(f'{p[\"id\"]:>5} | {p[\"status\"]:>8} | {p[\"title\"][\"rendered\"]:<40} | {p[\"link\"]}')
print(f'\nTotal: {len(data)} pages')
"
```
Reveals every page slug (including drafts/pending if exposed), hidden pages not in navigation, and the full site content inventory in one shot.

Also check for custom modules outside standard CMS directory structure:
```
/.cloud/module/     # Elementor Cloud custom modules — MCP/Angie AI agent bridges, custom business logic
/.cloud/rum/        # Elementor Cloud OpenTelemetry RUM (Real User Monitoring, performance tracing)
/_next/             # Next.js
/api/ or /graphql/  # Custom API endpoints
```

**Elementor Cloud signature detection (comprehensive):**
When `.cloud/` paths are found, check for ALL of these in sequence — they often co-occur:
```bash
# 1) HTTP header fingerprint
curl -sI https://example.com/ | grep -iE "x-powered-by|ec-cdn|ec-coldstart|ec-source"

# 2) Check for MCP/Angie agent connector (see references/mcp-angie-connector-detection.md)
# 3) Check for OpenTelemetry RUM exporter
curl -sI "https://example.com/.cloud/rum/otel-rum-exporter.js" | head -5

# 4) Check for Elementor Cloud hosting signature via DNS
dig +short example.com | head -3
# Elementor Cloud IPs: 188.114.96.0/20 range (Cloudflare proxied)
```

```javascript
// Combined browser console probe for Elementor Cloud site fingerprint
const scripts = Array.from(document.querySelectorAll('script[src]')).map(s => s.src);
const isElementorCloud = {
  hasAngieMCP: scripts.some(s => s.includes('angie-mcp')),
  hasOTELRUM: scripts.some(s => s.includes('otel-rum')),
  hasCloudPath: scripts.some(s => s.includes('/.cloud/')),
  hasElementor: !!document.querySelector('[data-elementor-type]'),
};
console.log('Elementor Cloud fingerprint:', isElementorCloud);
```

If `hasAngieMCP && hasOTELRUM && hasElementor` are all true: the site is on **Elementor Cloud with AI agent infrastructure** — unusual for conventional businesses but expected for tech-forward fintech/crypto sites.

**Detect React Native Web / Expo apps (app subdomains):**

```javascript
// Check for React Native Web + Expo signatures
const html = document.documentElement.outerHTML;
const rnwSignals = {
  reactNativeStylesheet: html.includes('react-native-stylesheet'),
  expoReset: html.includes('expo-reset'),
  sonnerToast: html.includes('data-sonner-toaster'),
  rnwCssClasses: (html.match(/css-[a-z0-9]+/g) || []).length > 5,
  reactNativeCssVars: html.includes('stylesheet-group'),
};

console.log('React Native Web signals:', rnwSignals);
// All true = React Native + Expo Web app (single codebase for iOS + Android + Web)
// Pattern: Sonner (alerts), Assistant font family, hide-scrollbar CSS
```

**Detect OpenTelemetry RUM (Elementor Cloud sites):**

```javascript
// Check for OTEL RUM exporter (Elementor Cloud signature)
const scripts = Array.from(document.querySelectorAll('script'));
const otelScript = scripts.find(s => s.src?.includes('otel-rum'));
if (otelScript) {
  const resp = await fetch(otelScript.src);
  const code = await resp.text();
  console.log('OTEL RUM found, version:', 
    code.match(/version\s*["']([^"']+)/)?.[1] || 'unknown');
}
// Also check traceparent meta tag
const trace = document.querySelector('meta[name="traceparent"]');
if (trace) console.log('Distributed tracing active:', trace.content);
```

**Check for service workers (with timing awareness):**

```javascript
// NOTE: navigator.serviceWorker.controller may return 'active' on first check
// but getRegistrations() returns empty if the SW was quick-register-then-unregister
// or if the page loaded before SW fully activated. Run BOTH checks.
const swInfo = {
  controller: navigator.serviceWorker?.controller?.scriptURL || null,
};
const regs = await navigator.serviceWorker.getRegistrations();
swInfo.registrations = regs.map(r => ({
  scope: r.scope,
  active: r.active?.scriptURL,
  waiting: r.waiting?.scriptURL,
}));
console.log('Service Worker info:', swInfo);
```

**Console probes for hidden page data:**
```javascript
// Next.js __NEXT_DATA__
JSON.parse(document.getElementById('__NEXT_DATA__')?.textContent || '{}')

// Elementor page data
document.querySelector('[data-elementor-type]')?.dataset

// Check localStorage for framework hints
Object.keys(localStorage)

// Check for service worker
navigator.serviceWorker?.controller ? 'active' : 'none'

// Check for MCP/Angie Agent bridges (Elementor Cloud sites)
const scripts = Array.from(document.querySelectorAll('script'));
const angieScripts = scripts.filter(s => s.src && s.src.includes('angie-mcp'));
if (angieScripts.length) {
  // Fetch the script to analyze: MCP protocol, agent registration, remote URL
  const r = await fetch(angieScripts[0].src);
  const code = await r.text();
  const remoteUrl = code.match(/url:\s*"([^"]+)"/)?.[1] || 'unknown';
  // Pattern: Elementor Cloud sites embed MCP servers for AI agent interaction
  console.log('Angie MCP found, remote:', remoteUrl);
}
```\n\nWhen findings are unusual (e.g., MCP/Angie connector on a banking site), note it as a code-level red flag alongside the business/legal red flags.\n\n#### Technique 8: SPA Shell Analysis via JS Bundle Inspection\n\nWhen the browser shows **0 interactive elements** and the HTML is just `<div id=\"root\"></div>`, the site is a JavaScript-rendered SPA. Your browser may be blocked by bot detection. Use curl to bypass and analyze the JS bundle directly:\n\n**Step 1: Grab the HTML to find the JS entrypoint**\n```bash\ncurl -sL https://example.com | grep -oE 'src=\"[^\"]*\\.js[^\"]*\"' | head -5\n# Returns: src=\"/assets/index-XXXXXX.js\"\n```\n\n**Step 2: Fetch and inspect the JS bundle for app-level strings**\n```bash\ncurl -sL https://example.com/assets/index-XXXXXX.js | strings | \\\n  grep -iE \"(app|movie|tv|stream|watch|video|korea|login|tmdb|api)\" | \\\n  head -30\n```\n\n**Step 3: Identify the data source / API dependency**\n```bash\n# Search for API keys, endpoints, or service names\ncurl -sL https://example.com/assets/index-XXXXXX.js | strings | \\\n  grep -iE \"(api_key|tmdb|themoviedb|graphql|firebase|supabase)\" | \\\n  head -20\n```\n\n**Step 4: Identify framework and library versions**\n```bash\ncurl -sL https://example.com/assets/index-XXXXXX.js | \\\n  grep -oE '\"[0-9]+\\.[0-9]+\\.[0-9]+\"' | sort -u | head -10\n```\n\n**Step 5: Extract localStorage / feature keys**\n```bash\ncurl -sL https://example.com/assets/index-XXXXXX.js | strings | \\\n  grep -iE \"(watchlist|favorite|bookmark|token|auth|session|user)\" | \\\n  head -20\n```\n\n**Step 6: Bundle size as richness heuristic**\n```bash\ncurl -sL https://example.com/assets/index-XXXXXX.js -o /dev/null -w \"JS: %{size_download} bytes\\n\"\ncurl -sL https://example.com/assets/index-XXXXXX.css -o /dev/null -w \"CSS: %{size_download} bytes\\n\"\n# < 100KB JS = basic; 100-500KB JS + Tailwind = moderate SPA; > 500KB = full-featured app\n```\n\n**When to use this technique:** `web_extract` failed, browser shows empty shell, and the HTML has `<div id=\"root\">`, `<div id=\"app\">`, or `<div id=\"__next\">`.\n\n### Layer 2: Background Search Strategy

Run multiple query angles to triangulate the site's reputation and context:

```
# Primary
"{domain}" review OR scam OR legit

# Company/team research
"{company name}" founder OR CEO OR team

# Regulatory flags
"{company name}" regulatory OR license OR lawsuit OR ban

# Crypto-specific (for token projects)
"{token ticker}" coinmarketcap OR coingecko OR rugpull
"{company name}" "exchange listing" OR MEXC OR listing
"{domain}" exit scam OR fraud

# Community signal
"{company name}" site:reddit.com
"{company name}" site:bitcointalk.org
```

**Query formulation tips:**
- Start broad with primary query to gauge overall profile
- Follow up with specific angles based on first-result patterns
- For crypto projects, always verify exchange listing and token contract independently
- Search for regulatory actions from the country named in the site's legal framework
- Reddit and BitcoinTalk give the best organic (non-paid) community sentiment

### Layer 3: Legal Document Extraction

Navigate to Terms & Conditions / Privacy Policy / AML pages. Use `browser_console` with JavaScript to extract specific clauses:

```javascript
// Find key legal headings (handles both h2/h3/h4)
const headings = Array.from(document.querySelectorAll('h2, h3, h4'));
const target = headings.find(h =>
  /governing law|jurisdiction|arbitrat|dispute resolution|limitation of liability|indemnif/i
    .test(h.textContent)
);

// Get all paragraph text under a section heading
function sectionText(headingEl) {
  let el = headingEl.nextElementSibling, text = '';
  while (el && !['H2','H3','H4'].includes(el.tagName)) {
    text += el.textContent + '\n';
    el = el.nextElementSibling;
  }
  return text;
}
```

For very long legal pages, search by text offset:
```javascript
const t = document.body.innerText;
const idx = t.indexOf('28. Governing Law');
if (idx > -1) t.substring(idx, idx + 2000);
```

**Key questions to answer in the analysis:**
1. What governing law and jurisdiction is specified? (e.g., "Interim Central Bank of Myanmar under NUG framework")
2. Who is named as the regulatory authority? (actual government agency or shadow/unrecognized body)
3. What AML/KYC standards are referenced? (e.g., "UK Money Laundering Regulations 2017")
4. Where is the company registered / domiciled?
5. What user protections exist (or are explicitly excluded)?
6. What is the liability cap? (Section on limitation of liability tells you risk allocation)
7. Last updated date of legal documents — recently updated is a green flag

### Layer 4: Claim Verification Checklist

Verify the site's most prominent claims against external sources:

- **Exchange listings**: Check the exchange directly (not just the site's claim)
- **Regulatory claims**: "Official banking partner of NUG" — research what NUG actually is
- **Team/advisors**: Check LinkedIn, news mentions for the named individuals
- **App presence**: Verify on App Store (check rating count, review dates) and Google Play
- **Partnership logos**: Click through — are they actually linked partner pages?
- **Token metrics**: Check CoinMarketCap/CoinGecko for actual supply, market cap, volume
- **Media features**: Open the media outlet articles — do they actually exist?

### Leptop/Replica (레플리카/가품) Site Detection Signals

When analyzing a site that sells luxury brand goods at heavy discounts, check for these specific replica signals using browser snapshot + HTML source:

**Signal table:**

| Signal | What to Check | Replica Indicator |
|--------|---------------|-------------------|
| **Meta title/description** | `document.querySelector('meta[name=\"description\"]')?.content` | Contains "레플리카", "미러급", "replica", "mirror grade" |
| **Pricing ratio** | Compare listed price to known retail | 10-20% of authentic retail = replica (e.g., Miu Miu 1,166,000원 → 233,200원 = 80% off) |
| **Brand catalog breadth** | Number of luxury brands listed | On-sells 10+ different luxury brands (LV, Prada, Fendi, Celine, Miu Miu, Goyard, etc.) without being a known authorized multi-brand retailer |
| **Model/serial numbers** | Product titles | Includes authentic model numbers (e.g., `5BB123_N88_F0011_V_OOO`) at discount prices — authentic serial numbers at 80% off = replica |
| **"정품" claim + deep discount** | Product title text | Explicitly says "정품" (genuine) with 50-82% discount = contradictory, strong replica red flag |
| **Representative nationality** | Footer business info | Chinese rep (ZHANG JIRONG, WANG, etc.) + Korean business license = common replica pattern |
| **Site creation date** | whois or meta dates | Very recent (weeks old) despite large product catalog (hundreds of items) |
| **Shopping system** | Check for WooCommerce, cafe24, Shopify | No standard e-commerce platform — custom-built product listing = avoiding platform TOS enforcement |
| **Discount uniformity** | All products | All items at 48-82% off — real businesses have varied margins, replica shops have uniform deep discounts |

**Priority:** One or two signals in isolation may be coincidence. 4+ signals together = almost certainly a replica/counterfeit operation. Report this finding clearly — the user may not realize the site is selling fakes.

**AdSense consequence:** Replica sites are on Google's **prohibited content list** (counterfeit goods). Applying for AdSense from such a site risks **permanent account termination** — the ban extends to the entire Google account (including YouTube, Ad Manager, etc.).

### AdSense/AdMob Monetization Eligibility Assessment

When the user follows up a site analysis with "Adsense 계정받는데 문제없나?" or similar, run this structured eligibility check using data already collected:

#### AdSense Prohibited Content Checklist

| Content Type | Detection Method | AdSense Impact |
|-------------|------------------|----------------|
| **Counterfeit goods (위조품/레플리카)** | Browser inspect (meta tags, pricing ratio, brand breadth) | 🚫 **Permanent ban** — Google has zero tolerance |
| **IPFS gateway on same domain** | Check if `domain/ipfs/` returns content | 🚫 **Guaranteed rejection** — uncontrolled content repository |
| **Copyrighted material (torrent, streaming)** | Search for `domain + download/watch/free` | 🚫 **Immediate rejection** |
| **Adult content** | Browse homepage + categories | 🚫 **Rejection** (AdSense allows limited but Korean context adds risk) |
| **Gambling/casino** | Check footer + search results | 🚫 **Rejection** |
| **Alcohol/tobacco/drugs** | Browse product categories | 🚫 **Rejection** |
| **Hacking/cracking/phishing tools** | Check content description keywords | 🚫 **Rejection** |

#### Site Maturity Requirements

| Requirement | How to Verify | Minimum Standard |
|------------|---------------|------------------|
| **Domain age** | whois creation date | 6+ months (newer = auto-reject at first stage) |
| **Content volume** | Browse shop/pages | 30+ pages or products with original descriptions |
| **Traffic** | Estimated from tier: Below 500 visits/day? | Very low traffic = human review more likely to reject for content issues |
| **Ad placement** | Check if ads would be intrusive | Ads must not block content; no popunders; no auto-redirects |

#### Required Legal Pages

Check each. Missing any = **certain rejection** at site review stage:

| Page | Browser Navigation | AdSense Requirement |
|------|-------------------|---------------------|
| **Privacy Policy** (개인정보처리방침) | `/privacy`, `/privacy-policy` | ✅ Required — must state what data is collected and how |
| **About Us** | `/about`, `/company` | ✅ Strongly recommended — proves business legitimacy |
| **Contact Page** | `/contact` | ✅ Required — valid email or physical address |
| **Terms of Service** (이용약관) | `/terms`, `/tos` | ✅ Recommended — shows site maturity |
| **Returns/Refund Policy** | `/returns`, `/refund` | ✅ Required for e-commerce — AdSense checks this |

#### Subdomain Strategy for Multi-Service Domains

When one domain hosts multiple services (e.g., store + IPFS gateway + social), use this matrix to recommend which subdomain to apply with:

| Scenario | Best Subdomain for AdSense | Strategy |
|----------|---------------------------|----------|
| Store + IPFS gateway on same root | `store.domain.com` or `shop.domain.com` | **Apply on subdomain only** — keep root clean. Add `robots.txt` blocking `/ipfs/` on the subdomain |
| Mastodon + blog + store | Whichever has original content and no user-generated content | **Blog or store subdomain** — Mastodon has UGC risk |
| New site (< 3 months) on root | None yet | **Wait 6 months** or build a separate aged domain for store |
| Multi-service on root with one clean subdomain | The cleanest subdomain | Isolate the AdSense candidate from risky services (IPFS, P2P, UGC platforms) |

If the site runs Clean Subdomain(s) + Risky Root Domain:
```
Google crawls root first. If root has prohibited content (IPFS, replica),
  → Google tags the domain as policy-violating
  → Even subdomain applications get rejected due to domain reputation (not just content)
```
**Mitigation:** Add `robots.txt Disallow: /` for all bots on root, and ensure the subdomain has no links to root content in its pages.

#### Risk Level by Site Type

| Site Type | AdSense Approval Odds | Notes |
|-----------|:---------------------:|-------|
| Legitimate e-commerce (your own products) | ✅ High (80%+) | Needs pages + 6 months age + traffic |
| Blog with original content | ✅ High | Easiest to approve |
| News aggregator | 🟡 Medium | Must add original commentary |
| Legitimate affiliate store | 🟡 Medium | Needs disclaimers per FTC |
| IPFS gateway on same domain | 🚫 Near-zero | Prohibited content risk |
| Replica/counterfeit products | 🚫 **Certain reject + permaban** | See replica detection section above |
| UGC platform (Mastodon, Loops) | 🟡 Low-Medium | User content = moderation burden, high reject rate |
| Brand dropshipping (authorized) | ✅ High | Needs business pages + contact info** |

#### Presentation Format

For the AdSense eligibility answer, format as a compact assessment:

```markdown
**🔍 {domain} AdSense 적합성 평가**

## ⛔ 결정: [승인 가능 / 거절 확실 / 리스크 있음]

## 주요 리스크 요인
- ❌ Counterfeit/replica — meta tags self-identify as 레플리카
- ❌ IPFS 게이트웨이 — `/ipfs/` 경로 존재 = Google이 통제 불가 콘텐츠로 판단
- ✅ Privacy Policy 있음
- ❌ 사이트 생성 2주 — 6개월 미만

## 필요한 조치
1. IPFS 게이트웨이를 별도 도메인으로 분리 + robots.txt 차단
2. Privacy / About / Contact 페이지 추가
3. 6개월 이상 운영 후 재신청

## 권장 대안
[제안: k-store.privseai.com 같은 깨끗한 서브도메인으로 신청]
```

Keep the assessment actionable — explain WHY it fails and WHAT they can do about it, not just "yes" or "no".

### Risk Assessment Framework

**Red flags to flag:**
- Operates under unrecognized/conflicted legal jurisdiction (shadow government, disputed territory, no registered office)
- Promises unsustainable high yields with vague risk disclosures
- Vague or anonymous team (no named CEO, no LinkedIn presence)
- Consistent scam/user-loss reports across independent review sources
- Regulatory warnings from recognized financial authorities
- Recently registered domain despite claiming long operational history
- Heavy crypto-only exposure (USDT-denominated everything, no fiat banking license)
- No independent security audit or attestation
- Partnership logos that don't link to actual partner pages
- Token listed only on small exchanges with low liquidity (MEXC minimal listing = low bar)

**Green flags to note:**
- Listed on recognized exchange(s) with verifiable trading volume
- Published App Store / Google Play apps with real user reviews and ratings
- Named executives with verifiable professional backgrounds
- Clear, well-written Terms and AML policies (even if under unusual jurisdiction)
- Media coverage from legitimate outlets (not just paid press releases)
- Active social media with genuine community engagement
- Transparent tokenomics and contract addresses

### Analysis Presentation Format

#### Format A: 코드분석 (Code/Tech Analysis Only)

When the user requested `코드분석` or equivalent, use this compact tech-stack-first format — no business commentary, no risk analysis:

```
**🔧 사이트 코드분석 — {domain}**

## 기술 스택 요약
| 계층 | 기술 |
|----|----|
| **CMS** | WordPress X.X.X |
| **페이지 빌더** | Elementor Pro X.X.X |
| **테마** | Hello Elementor X.X.X |
| **호스팅** | Elementor Cloud (x-powered-by 확인) |
| **CDN** | Cloudflare + Elementor Cloud CDN |
| **자바스크립트** | jQuery X.X.X, ... |
| **폰트** | Google Fonts |

## HTTP 헤더 분석
`curl -sI` 결과에서 hosting/CDN fingerprint 요약

## 발견된 플러그인 / 모듈
- plugin-name vX.X
- custom module 경로 (/.cloud/module/ 등)

## 특이사항 / 코드 레벨 플래그
- WordPress REST API 노출 여부
- 커스텀 API 엔드포인트
- 보안 헤더 설정
```

Keep it one screen. No risk assessment, no business model, no revenue estimates unless the user explicitly asks for those next.

#### Deep Code Analysis Pattern (for `코드분석` requests)

When the user asks for **사이트 코드분석** specifically, use this multi-protocol sequence to get maximum code-level intel:

1. **Browser navigate** → extract DOM structure (page sections, navigation, footers)
2. **Browser console (meta + scripts)** → detect CMS, framework, plugins, version strings
3. **Terminal curl -sI** → HTTP headers (hosting fingerprint, CDN, cache behaviour, security headers)
4. **Terminal curl + python** → WP REST API full page dump (`/wp/v2/pages?per_page=100` → python table of all slugs/titles/statuses)
5. **Terminal curl** → `.cloud/` modules, unusual script paths, robots.txt, XML-RPC
6. **Cross-validate** → DNS lookups on subdomains, check app domain separately

The layered approach avoids bias: browser shows the UI surface, console shows runtime JS, curl shows infra, REST API shows site structure. Together they triangulate the full tech picture.

#### Format B: 일반 분석 (Business/Legal/Risk Analysis)

For a comprehensive analysis, present findings in structured sections:

```
**📊 {domain} 종합 분석**

## 2. 주요 서비스/제품
[bullet list of services with short descriptions]

## 3. 기술 스택
[blockchain, payment rails, platform details]

## 4. 통계 (사이트 자체 주장)
[self-reported metrics — label as such]

## 5. 법적 구조 및 규제
[governing law, regulator, AML framework, red flags]

## 6. 주요 인물 및 지지자
[named executives, supporters, partners — with verification status]

## 7. 종합 평가
[risk summary with red/green flags and recommendation]
```

Adapt structure to analysis depth needed — some sites need deep legal/regulatory analysis, others need technical or tokenomic assessment.

## Pitfalls

- **web_extract fails with 'search-only backend'**: If your extract backend is DuckDuckGo (ddgs), calling `web_extract()` on any URL will fail with `"DuckDuckGo (ddgs) is a search-only backend"`. This does NOT mean the site is down — it means you need to fall through to alternative methods in this order:
  1. `browser_navigate` — can render JS, but may show empty shell under bot detection
  2. `terminal(… curl -sI …)` — check HTTP status, content-length, content-type, server headers
  3. `terminal(… curl -sL …)` — fetch HTML body; if `<div id="root"></div>`, it's an SPA
  4. `terminal(… dig +short …)` + `terminal(… whois …)` — DNS and domain registration check
  5. `terminal(… curl -sL | strings | grep -iE …)` — JS bundle analysis (see Technique 8 below)
  
  **Document your fallback chain explicitly in the report** so the user knows the site was reached through multiple methods, not just web_extract.

- **SPA sites show empty browser shell**: Modern SPAs (React, Vue) served behind bot detection or simple curl show only `<div id="root"></div>` in the HTML. The browser tool may render 0 interactive elements. Do NOT report the site as "down" or "empty" — instead, proceed to JS bundle analysis (Technique 8).

- **Context-switching in short-command workflows**: Korean users who speak in very short commands may switch contexts abruptly. **Two failure modes:**
  - *Mode A — User names a new technology/topic*: When they say a single technology name (e.g., "Dtube") mid-analysis, do NOT assume it's about the current site. First check local git repos (`/root/*/` directories) — the user likely already owns a related local codebase.
  - *Mode B — User refers back to a previously mentioned target*: When they say `사이트 코드분석` or any shortened reference, **check what the original conversation subject was** before the context was hijacked by a different task. If you were building a K-store and they say "사이트 코드분석", they are probably NOT talking about the K-store — they mean the original site they asked about. **Re-verify the target URL**: re-read the conversation history to identify the originally requested domain before proceeding. Failing to do this wastes multiple turns and frustrates the user.
- **Never speculate about unrelated tech**: If the site doesn't use a technology the user mentioned, stop looking. Don't search for it elsewhere on the web assuming it's connected. If local repos don't have it either, ask what they mean.
- **Similarweb blocks automated access** (CloudFront). Try from browser or use alternate sources. If blocked, report `[blocked]` rather than fabricating data.
- **`browser_console` content counting inconsistency**: On highly dynamic or complex sites, `browser_console(expression='document.querySelectorAll("a[href*=\"/dm/\"]").length')` (or similar specific link/content queries) may incorrectly return 0, even when the `browser_snapshot` clearly shows the elements.
  - **Workaround**: Instead, use `browser_console(expression='document.querySelectorAll("img").length')` as a heuristic to count video thumbnails or other visually distinct repeating elements. Iteratively `browser_click` any "Load more" or pagination buttons (e.g., `ref=e18`, `e19`, `e20`, etc.), `browser_scroll(direction="down")` to ensure new content is rendered, and re-count images until the count stabilizes or no more "Load more" buttons are found. This provides a reliable proxy for dynamic content count.
- **Piracy/streaming/illegal sites** use low-quality ad networks (popunders, redirects) with CPMs as low as $0.30–$0.50. Standard CPM estimates overstate their revenue by 3-10x.
- **CPM varies by geography**: US/EU traffic commands 5-10x higher CPM than developing-market traffic. Always check the country breakdown.
- **Revenue ≠ profit**: Many high-traffic sites operate at a loss (Dailymotion had negative equity despite $106M revenue).
- **Private companies** rarely publish revenue. Third-party estimates (TechList, GetLatka) have wide error margins.
- **Do NOT save one-off findings** to memory. The skill IS the methodology; individual site data belongs in `references/` if it serves as a benchmark for future estimates.
- **Big sites have multiple parent entities**: Dailymotion is a subsidiary; its revenue may be bundled into Canal+ group filings.
- **UI language ≠ subtitle language**: A platform may support 183 interface languages but only 47 subtitle languages. Always check each layer (UI, subtitles, auto-translate, customer support) separately.
- **"Available in N languages" can be misleading**: Wikipedia's "Available in" field often mixes UI, subtitles, and customer support languages into one number. Cross-verify against the actual site or help center.
- **Subtitle translation is often paywalled**: Many platforms (including Dailymotion) offer auto-translate only to premium subscribers. Free-tier language support is usually narrower.
- **Location selectors may not reveal all options**: Some platforms use IP-based auto-detection rather than manual language selectors. The footer "Location" picker may show countries, not languages — these are different dimensions.
- **Torrent sites use domain rotation** — a user asking about `torrentzota187.com` means the same site rotates subdomain numbers. Check for mirror patterns (185, 187, 96, 170) — each new mirror loses 5-15% of returning visitors.
- **Histats is the default analytics for Korean free sites** — it's free and unfiltered, counting all traffic including bots. Adjust estimates downward by 20-40% for bot traffic.
- **Post IDs on Korean torrent sites are sequential** — the difference between two timestamps gives post velocity; use this to cross-check traffic estimates.

## Example Benchmarks (for calibration)

| Site | Est. Monthly Visits | Est. Annual Revenue | Est. RPM |
|------|:-------------------:|:-------------------:|:--------:|
| YouTube | 2.5B+ | $35B+ | $8–12 |
| Dailymotion | 215M–568M | ~$106M | $1.50–3.00 |
| Medium | 100M+ | ~$80M | $2–4 |
| Typical news site (1M visits/mo) | 1M | $24K–$120K | $2–10 |
| **Korean torrent (mid-tier, e.g. 토렌트좋다)** | **~15K–25K/day** | **~$3K–$8K/month** | **$0.50–$1.00** |

## Related Skills

- `payment-system-analysis` — When the user asks about payment processors, pricing, or business model (tokens vs subscription vs PPV), not just traffic/revenue estimation. These two skills are complementary: use `website-research` for traffic/revenue, `payment-system-analysis` for payment infrastructure.

## References & Tools

- `web_search` — primary discovery tool
- `browser_navigate` + `browser_console` — live site inspection and ad element counting
- `terminal` (curl/whois) — HTTP and domain health checks
- `skill_view(this_skill, file_path='references/<domain>-analysis.md')` — to load past analysis reports for comparison
- `references/crypto-shadown-bank-analysis.md` — reference example for crypto/shadow-government bank analysis pattern
- `references/analysis-benchmarks.md` — real-world traffic/revenue calibration data (Dailymotion, nooo9.tv)
- `references/web-security-checklist.md` — external web application security vulnerability assessment checklist (8-phase methodology: HTTP headers, API exposure, WordPress checks, config leakage, JS analysis, auth analysis, tech fingerprinting, CDN analysis)
- `references/mcp-angie-connector-detection.md` — detecting MCP/Angie AI agent bridges embedded in Elementor Cloud sites (protocol, detection patterns, investigation methodology)
- `references/rnw-expo-app-detection.md` — detecting React Native Web / Expo apps on app subdomains (DOM signals, fingerprint patterns, springdevelopmentbank.com example case)
- `references/web-research-methodology.md` — web research methodology
- `references/cloudflare-image-download.md` — Cloudflare-protected image download patterns
- `references/brisbane-bmw-mobile-mechanics.md` — Brisbane BMW mobile mechanics reference
- `references/korean-torrent-site-analysis.md` — Korean torrent site traffic & revenue estimation (Histats detection, domain rotation patterns, CPM benchmarks)
- `references/bulk-link-extraction.md` — Extract ALL external links from a source directory (주소모음) site and bulk-import to a link collection DB (browser recon → curl HTML → regex extraction → SQL batch insert). Covers table extraction, description list parsing, numbered-link matching.
- `references/ipfs-privacy-proxy-system.md` — IPFS snapshot + proxy fallback privacy layer for link directories. Snapshot engine (wget + ipfs add), proxy endpoint, IPFS gateway, auto-pinning, admin UI, cron job.
