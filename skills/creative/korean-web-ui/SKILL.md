---
name: korean-web-ui
description: "Design premium Korean-language web UIs with tailored typography, layout conventions, and deployment patterns. Covers SaaS landing pages, payment/PG pages, and corporate sites built with Astro + Caddy."
version: 3.0.0
author: Hermes Agent
tags: [design, korean, ui, saas, landing-page, astro, caddy, design-porting, reference-replication]
---

# Korean Web UI Design

This skill captures design conventions and user preferences for building Korean-language web UIs, especially SaaS landing pages and fintech/payment pages.

## Design Library Available on Server: open-design

The `/root/open-design/` directory contains the full **open-design** project (github.com/nexu-io/open-design) — a comprehensive design system and template library. Use it for UI inspiration and design token extraction:

- **`/root/open-design/design-systems/`** — 150+ design system definitions (Apple, Coinbase, Bento, Binance, Claude, Airbnb, etc.). Each has a `DESIGN.md` with color palette, typography, and component specs, plus `tokens.css` with CSS custom properties ready to paste.
- **`/root/open-design/design-templates/`** — 30+ design templates (dashboards, decks, PPT, HTML prototypes, etc.) with baked `example.html` files.
- **`/root/open-design/apps/`** — Full Next.js web app + daemon + desktop app (not needed for simple UI work; use design-systems for reference).

### How to Use

```bash
# Browse available design systems
ls /root/open-design/design-systems/ | head -20

# Read a specific system (e.g., Coinbase for fintech)
cat /root/open-design/design-systems/coinbase/DESIGN.md
cat /root/open-design/design-systems/coinbase/tokens.css

# Copy tokens.css for a design system
cp /root/open-design/design-systems/coinbase/tokens.css /path/to/your/project/
```

### Best Fits for Financial/Data UIs

| Design System | Style | Best For |
|--------------|-------|----------|
| Coinbase | Blue accent, clean, trust-focused | Exchange rates, fintech dashboards |
| Bento | Modular grid, card-based | Data dashboards, stats pages |
| Binance | Crypto exchange, dark/light | Trading interfaces, market data |
| Apple | Premium white, minimal | Any production UI |
| Claude | AI-inspired, clean | Agent interfaces, chat UIs |

## Design Approach: Reference-First

When building a new design or restructuring an existing one, prefer:
1. **Find a reference** — analyze a well-designed site that embodies the desired feel
2. **Extract the design system** — colors, typography, spacing, layout patterns
3. **Map content structure** — reference sections → target content sections
4. **Mockup first** — validate the design direction in HTML before building
5. **Implement** — rebuild the target to match

This user often pivots design styles. Always reference a concrete example rather than guessing.

---

## CURRENT Active Design Direction (Jun 2026): DADA Universe / iOS-Style

**The user explicitly rejected the Hermes-style direction and stated:**
> *"아이폰스타일 디자인만 선호해"* — iPhone / iOS-style design only
> *"너의 디자인을 쓰지마"* — do NOT use your own design ideas
> *"배경변경 menu-1 과 똑같이"* — background must match DADA Universe

- **Philosophy:** iOS SpringBoard aesthetic, DADA Universe yellow gradient, glassmorphism
- **Background:** MUST match menu-1 exactly. User said "바탕색 노란색도 100% menu-1 과 일치하게". Use `linear-gradient(180deg, #fef01b, #f9d423 40%, #ffe082 70%, #fff8e1) fixed` — the `fixed` prevents gradient from scrolling.
- **Text color:** Dark brown `#3e2723` (NOT white on dark backgrounds)
- **Reference:** `privseai.com/menu1/` — the DADA Universe UI

### ⚠️ CRITICAL: Emoji Icon Rule
**Emoji icons are UNACCEPTABLE** — user considers them "촌스럽다" (tacky/uncool).
- Use **inline SVG icons** (stroke-based, white, 28×28, stroke-width=1.8~2, rounded linecap)
- NEVER use emoji characters (🛒, 🏠, 📋, etc.) for category icons
- Exception: section links in nav menus may use emoji
- SVG icons should be bold, minimal line-art style with `stroke="#fff"` and `fill="none"`

### DADA Universe Design System

#### 0. Layout
- **iPhone-style padding:** `48px 16px 100px` (top, sides, bottom for dock)
- **Max content width:** `420px` (iOS modal width)
- **Grid:** `repeat(3, 1fr)` (mobile), `repeat(4, 1fr)` (600px+), `repeat(5, 1fr)` (900px+)
- Gap: 8px (tight iOS grid)

#### 1. Color Palette
```css
--bg-gradient: linear-gradient(180deg, #fef01b, #f9d423 40%, #ffe082 70%, #fff8e1);
--text-primary: #3e2723;       /* dark brown headings */
--text-secondary: rgba(62,39,35,0.6); /* body text */
--text-muted: rgba(62,39,35,0.4);     /* subtext */
--text-light: rgba(62,39,35,0.5);
--ios-blue: #007aff;           /* phone links, buttons */
--glass-bg: rgba(255,255,255,0.7);    /* frosted glass */
--glass-heavy: rgba(255,255,255,0.92); /* modal background */
--dock-bg: rgba(255,255,255,0.75);    /* bottom dock */
--border-light: rgba(255,255,255,0.5);
```

#### 2. iOS Components

| Component | Style |
|-----------|-------|
| **Search bar** | White glass `rgba(255,255,255,0.7)`, `border-radius: 14px`, `backdrop-filter: blur(20px)`, focus→`opacity 0.9` |
| **Category tabs** | White glass pills, `border-radius: 22px`, `backdrop-filter: blur(20px)`, active→solid white + shadow |
| **Card icons** | **62×62px**, `border-radius: 16px`, gradient bg, `box-shadow: 0 4px 12px rgba(0,0,0,0.4)` (matches menu-1 exactly) |
| **Section card** | Frosted glass card wrapping each category: `rgba(255,255,255,0.55)` bg, `backdrop-filter: blur(20px)`, `border: 1px solid rgba(255,255,255,0.7)`, `border-radius: 16px`, `padding: 16px 16px 8px`, `box-shadow: 0 2px 20px rgba(0,0,0,0.08)` |
| **Modal** | Bottom sheet: rounded top corners (20px), glass bg, drag handle bar (36×5px gray), iOS blue phone link |
| **Dock** | Fixed bottom, `border-radius: 30px`, glass bg, box-shadow, 48×48px icons |
| **Time** | Large `64px`, `font-weight: 200`, centered, semi-transparent |
| **Date** | `15px`, `font-weight: 500`, centered, muted |
| **Labels** | `max-width: 80px`, `font-weight: 600`, dark brown text |

#### 3. Category Icon Colors

**⚠️ CURRENT (Jun 2026): menu-1 Exact Match**

After user said "아이콘 색도 menu-1 과 똑같이" and "Menu-1 과 아이콘색을 일치", the colors are menu-1's original icon gradients. The `COLORS` map entries have 2 or 3 colors. Rendering uses `co.join(',')` with `linear-gradient(145deg, ...)`.

| Category | menu-1 Class | Gradient |
|----------|-------------|----------|
| 한국식당 | `.i-dtube` | `#ff0000` → `#cc0000` → `#990000` |
| 중화요리 | `.i-peertube` | `#ffcc00` → `#ff9500` |
| 양식/로컬식 | `.i-uni` | `#f093fb` → `#f5576c` → `#f093fb` |
| 일식당 | `.i-bot` | `#af52de` → `#5856d6` |
| 씨푸드 | `.i-dada` | `#00d2ff` → `#3a7bd5` → `#1e5abc` |
| 케이준/해산물 | `.i-live` | `#ff2d55` → `#ff3b30` |
| 마트/반찬가게 | `.i-masto` | `#6364ff` → `#563acc` |
| 커피/베이커리 | `.i-hermes` | `#ff6b35` → `#ff8c42` → `#ff6b35` |
| 과일/빙수 | `.i-shopping` | `#ff9500` → `#ff9f0a` |
| 미용실 | `.i-apps` | `#5ac8fa` → `#007aff` |
| 미용/스파/마사지 | `.i-dalink` | `#007aff` → `#0051d5` |
| 이발관 | `.i-puter` | `#8e8e93` → `#636366` |
| 부동산 | `.i-pay` | `#34c759` → `#30b350` |
| 기타편의시설 | `.i-tv` | `#48484a` → `#3a3a3c` |
| 스크린골프 | `.i-shorts` | `#000` → `#ff0050` → `#00f2ea` |
| 교회/성당 | (iOS purple) | `#af52de` → `#3751b5` |
| 주요기관 | (iOS gold) | `#ff9f0a` → `#e88a00` |
| 병원/약국 | (iOS light blue) | `#64d2ff` → `#007aff` |
| 학교/학원 | (iOS green) | `#30d158` → `#248a3d` |

**Gradient rendering (supports 2 or 3 colors):**
```javascript
'background:linear-gradient(145deg,'+co.join(',')+')'
```

**Superseded palettes history:**
- **Pastel** (user said "파스텔톤으로") → immediately rejected for...
- **Rich/Saturated / Jewel Tones** (user said "색상진하고 세련돼게") → rejected for...
- **menu-1 Exact** (user said "menu-1 과 똑같이") → ✅ FINAL

Full pastel + jewel maps are in `references/emoji-to-svg-pattern.md`.

#### 3. Typography
- **Font:** System default (no explicit font-family — let iOS use SF)
- **Header:** 34px/700, letter-spacing -0.5px
- **Section title:** 22px/700
- **Business name:** 14px/600, max 80px wide
- **Modal phone:** 24px/700, #007aff
- **Modal info:** 15px/400

#### 4. Glassmorphism Rules
- ALL surfaces use `backdrop-filter: blur(20-30px)` + `-webkit-backdrop-filter`
- Background alpha: 0.6~0.92 depending on importance
- White borders on glass elements for depth

---

## Alternate Design Direction: Hermes-Style (White Minimal)

**Superseded as of June 2026** — user rejected this style. Keep for reference only.

- **Reference site:** `https://hermes-agent.org/ko/`
- **Philosophy:** Minimalist, content-first, white/gray palette, no decorative elements

### 1. Color Palette
```
--bg-white:       #ffffff     /* page background */
--bg-gray-50:     #f9fafb     /* section alt background */
--bg-gray-100:    #f3f4f6     /* hover states */
--bg-gray-900:    #111827     /* buttons, dark sections, code blocks */
--text-primary:   #111827     /* headings */
--text-secondary: #4b5563     /* body text */
--text-muted:     #6b7280     /* secondary body */
--text-light:     #9ca3af     /* meta, labels */
--border:         #e5e7eb     /* card borders */
--accent:         #7c3aed     /* purple brand accent (DADA) */
--accent-light:   #f5f3ff     /* badge backgrounds */
--accent-border:  #e9d5ff     /* badge borders */
--shadow-sm:      0 1px 2px rgba(0,0,0,0.05)
--shadow-md:      0 4px 6px rgba(0,0,0,0.07)
--radius:         8px         /* rounded-lg */
--radius-pill:    50px
```

### 2. Typography Hierarchy
| Element | Size | Weight | Notes |
|---------|------|--------|-------|
| Hero H1 | 56px (mobile: 32px) | 800 | letter-spacing -0.03em |
| Section title | 36px (mobile: 28px) | 800 | No decoration |
| Section subtitle | 18px | 300 (light) | Gray (#6b7280), centered |
| Card heading | 16px | 600 (semibold) | Left-aligned |
| Card body | 14px | 400 | Gray (#6b7280) |
| Hero stats number | 36px | 800 | Plain gray-900, no gradient |
| Badge/label | 12px | 600 | Small pill |
| Code | 13px monospace | — | Dark bg (#111827) |
| Caption | 12px | 400 | Light gray (#9ca3af) |

**Font:** `Inter` only. Font smoothing always on.

### 3. Layout
- **Max-width:** `1280px` (max-w-7xl)
- **Section padding:** `100px` vertical (mobile: `60px`)
- Center alignment: Hero, section titles, subtitles, stats
- Feature cards: **LEFT-ALIGNED** (not centered)
- 2-column layouts for About section, Capabilities table
- 3-column grids for feature cards, dark-section cards

### 4. Navigation (Glass Effect)
- Fixed top, `height: 64px`, `backdrop-filter: blur(12px)`
- `background: rgba(255,255,255,0.8)`, `border-bottom: 1px solid #e5e7eb`
- Logo: text + small purple "D" square
- Nav links: 14px/500, gray-600, rounded-lg hover
- CTA button: gray-900 bg, white text, rounded-lg
- Mobile: hamburger, fullscreen overlay

### 5. Hero Section
- Background: `linear-gradient(180deg, #ffffff, #f9fafb)`
- Grid pattern overlay via CSS (opacity 0.03 purple lines)
- Hero badge: small pill with purple tones
- CTAs: `border-radius: 8px` (NOT pill shape)
- Primary: gray-900 bg; Secondary: gray-200 border
- Stats: 4-col grid, plain gray-900 numbers, no gradient
- NO orbs/blobs, NO floating animations

### 6. Feature Cards (6 max)
- Compress 12 features into 6 by combining related ones
- White bg, `1px #e5e7eb` border, `border-radius: 12px`
- Hover: subtle shadow, no glow effects
- Icon: 44×44px rounded 10px, colored bg per category
- SVG icons (24px, stroke-width 1.8), color matched to container
- Title: 16px/600 left-aligned
- Body: 14px/400 gray-600 left-aligned

### 7. Capabilities Table (NEW)
- 2-column grid of row cards
- Fixed format: category label (12px/600 purple uppercase) | description (14px) | checkmark (green)

### 8. About Section (2-Column Text)
- `grid md:grid-cols-2`, gap 48px
- 15px/400, line-height 1.8, no borders
- Small meta line below

### 9. Dark Section (Hyperswitch / Feature Highlight)
- Background: `linear-gradient(135deg, #111827, #1f2937)`
- 3-column grid of dark cards with subtle glass effect

### 10. Quick Start Section (NEW)
- 5 numbered steps with code blocks
- Step number: 40px circle, gray-900 bg
- Code: dark bg, green commands, gray comments

### 11. CTA Section
- Dark gradient bg, white button with arrow

### 12. Footer
- 4-column grid: brand + 3 link columns + bottom bar

### 13. Animation Policy (Minimal)
- ONLY essential hover transitions (0.15s)
- NO scroll-reveal, NO count-up, NO parallax, NO orbs
- Pure static content, graceful loading

## Design Porting Workflow

### Step 1: Reference Analysis
- Navigate to reference site via playwright
- Take section-by-section screenshots
- Extract HTML for structure analysis
- Use vision_analyze for visual design breakdown

### Step 2: Extract Design Tokens
Document from reference:
- Color palette (all values)
- Typography (sizes, weights, spacing)
- Layout (max-width, grid patterns)
- Component styles (cards, buttons, nav, code blocks)

### Step 3: Map Content Structure
```
Reference Section          → Target Content
─────────────────────      ─────────────────────
Nav (glass, fixed)         → target nav
Hero (badge+h1+stats)      → target hero
Feature Cards (3col)       → target features (6 max)
Capabilities Table         → target specs
About (2-col)              → target about
Dark Section               → target highlight
Quick Start (numbered)     → target setup guide
CTA + Footer               → target CTA + footer
```

### Step 4: Mockup Before Building
- Create single self-contained HTML file
- Screenshot with playwright for user approval
- Iterate on mockup before touching real code

### Step 5: Implement
- Rewrite layout ASTRO file (CSS + HTML)
- Rewrite page content per mapping
- Build, deploy, verify

## Deployment (Caddy Direct File Serving — Preferred)

**As of May 2026, the user prefers Caddy over Nginx.** User explicitly said "delete nginx" — serve all static files directly via Caddy.

```caddy
# kbizhub.com — complete static site pattern
http://kbizhub.com:80 {
    # Redirect root → sub-path
    redir / /payment/ 301

    # Astro assets: long-term cache
    handle /_astro/* {
        root * /var/www/kbizhub/public
        file_server
        header Cache-Control "public, max-age=31536000, immutable"
    }

    # Main app pages
    handle_path /payment/* {
        root * /var/www/kbizhub/public/payment
        file_server
        header Cache-Control "no-store, no-cache, must-revalidate"
    }

    # Default: serve static files
    handle {
        root * /var/www/kbizhub/public
        file_server
        header Cache-Control "no-store, no-cache, must-revalidate"
    }

    encode gzip zstd
}
```

### Nginx → Caddy Migration

When migrating from Nginx (`reverse_proxy localhost:8080`) to Caddy direct serving:

1. **Stop nginx**: `systemctl stop nginx && systemctl disable nginx`
2. **Replace Caddy reverse_proxy block** with `file_server` block
3. **Replicate Nginx behaviors**:
   - `rewrite ^/$ /path/ permanent;` → `redir / /path/ 301`
   - `location /path/ { alias /...; }` → `handle_path /path/* { root * /...path; file_server }`
   - `location /_astro/ { alias /...; }` → `handle /_astro/* { root * /...; file_server }`
4. **Reload**: `systemctl reload caddy`
5. **Verify**: Curl all routes, check status codes

### Modular Caddy Config with `import`

For larger setups, split Caddy config into files and use `import`:

```
# /etc/caddy/Caddyfile — main file
import Caddyfile.kbizhub
import Caddyfile.privseai

# /etc/caddy/Caddyfile.kbizhub — site-specific block (site block only)
http://kbizhub.com:80 {
    ...
}
```

**Pitfall**: `import` injects content at the import point. Make sure imported files contain valid Caddy blocks, not orphaned directives.

### Multi-route Static Site Checklist

| Element | Caddy Directive |
|---------|----------------|
| Root redirect | `redir / /path/ 301` |
| Page with sub-path | `handle_path /path/*` |
| Assets from same root | `handle /_astro/*` |
| Favicon | `handle /favicon.ico` |
| Catch-all | `handle { ... }` |
| Compression | `encode gzip zstd` |
| Cache headers | `header Cache-Control "..."` |

### Nginx NOT preferred (removed)

The user explicitly said "delete nginx" — do not introduce nginx as an intermediate layer between Caddy and static files. Caddy serves files directly.

## Astro Pitfalls with Code Blocks
- Curly braces `{}` in HTML inside Astro templates cause build errors
- Fix: use `&lcub;` for `{` and `&rcub;` for `}`
- Emoji in HTML inside Astro: use hex entities (`&#x1f310;`) instead of raw emoji
- Entities like `·` use `&middot;`, `—` use `&mdash;`

## Pitfalls
- CURRENT style is iOS/DADA Universe — do NOT fall back to Hermes white-minimal unless user explicitly asks
- Icons MUST be SVG, never emoji (user finds emoji "촌스럽다")
- Background: MUST use DADA yellow gradient, NOT dark purple or white minimal
- Text: dark brown #3e2723, NOT white
- Do NOT use Noto Sans KR when style uses system font
- When porting, extract EXACT values, do not approximate
- Use `cp -r dist/* target/` not `cp -r dist/ target/`
- **Caddy direct file serving preferred over nginx** — user explicitly said "delete nginx"
- Buttons are `rounded-lg` (8px), NOT pill shape in Hermes style
- No gradient text on stats — plain solid gray-900
- User communicates in **structure/architecture terms**, not content assumptions. If they say "same", re-examine infrastructure — don't assume it's a cache issue.

### Design Iteration Pattern
**The user will ask you to change colors, then immediately change them again.** Do NOT get attached to any palette until the user stops asking for more changes. This session's color evolution: pastel → rich/saturated jewel → menu-1 exact. Each iteration is user-driven, not your call to make.

When the user says "색상진하고 세련돼게" (rich/saturated) or "파스텔톤으로" (pastel), apply the change and expect a follow-up correction. The final state will stabilize after 2-3 iterations.

### menu-1 Design System: ALWAYS the Source of Truth
- When asked to design/change anything, first check `privseai.com/menu1/` — it IS the design system
- **DO NOT invent your own styles, colors, or gradients** — user said "너의 디자인을 쓰지마" (don't use your design)
- Every visual element must trace back to menu-1: background, icon colors, icon size, border radius, shadows, card containers
- The user will NOT tell you to reference menu-1 explicitly each time — this is now the default expectation
- Menu-1 background: `linear-gradient(180deg, #fef01b, #f9d423 40%, #ffe082 70%, #fff8e1) fixed` — the `fixed` prevents gradient from scrolling
- Menu-1 icon gradients use 145deg angle
- Menu-1 icons are 62×62px with 16px border-radius and `0 4px 12px rgba(0,0,0,0.4)` box-shadow
- Menu-1 section cards (frosted glass): `rgba(255,255,255,0.55)` bg with backdrop-filter blur

### Design Scope: Color-Only Changes Preferred

This user has a strong preference: when they say "copy the theme from X" or "apply X design to Y", they mean **change the COLOR SCHEME of the existing layout**, not perform a full theme/tech-stack replacement.

**Do NOT:**
- Switch CMS themes (e.g. Kadence → Blocksy) unless explicitly directed
- Replace the layout/structure of the existing site
- Migrate to a different CMS or framework
- Copy the reference site's HTML structure

**DO:**
- Update CSS color variables (palette, backgrounds, text, accents)
- Keep the existing theme, layout, and technology stack
- Change only visual appearance (colors, gradients, shadows)

### WordPress mu-plugin Quirks

Files in `wp-content/mu-plugins/` must be owned by `www-data:www-data` with `644` permissions — otherwise WordPress silently fails to load them (no visible error, just `Permission denied` in PHP error logs).

### Blocksy Theme CSS

See `references/wordpress-blocksy-css.md` for:
- Header/footer hiding CSS selectors (data-header is on `<body>`, not `<header>`)
- Blocksy CSS variable structure
- Theme switching between Blocksy and Kadence

### Emoji → SVG Icon Replacement

See `references/emoji-to-svg-pattern.md` for the exact code pattern to replace emoji icons with inline SVG icons in business directory pages. Covers detection logic, rendering, and which icons to replace.
