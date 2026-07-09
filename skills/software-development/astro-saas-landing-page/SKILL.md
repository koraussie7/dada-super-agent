---
name: astro-saas-landing-page
description: Build premium SaaS landing pages with Astro — theming, components, dark mode, animations, and Caddy deployment.
version: 1.1.0
---

# Astro SaaS Landing Page

Pattern for building premium SaaS landing pages in Astro with custom CSS theming (no Tailwind dependency), targeting a **light lavender + purple gradient** aesthetic inspired by templates like Colorlib's SaaSify.

## Architecture

```
astro-project/
├── src/
│   ├── layouts/
│   │   └── PGLayout.astro     # Global layout: theme CSS vars, nav, footer, scripts
│   └── pages/
│       └── payment/
│           └── index.astro     # Page content: hero, features, pricing, etc.
├── public/
│   └── images/
│       └── hero-*.jpg         # Testimonial/hero images
├── dist/                       # Astro build output
└── astro.config.mjs
```

## Theme System (CSS Custom Properties)

Choose a palette based on brand identity:

### Light Theme (default — lavender SaaS)
```css
:root {
  --bg: #f5f3ff;              /* Light lavender background */
  --bg-secondary: #ede9fe;
  --bg-card: #ffffff;          /* White cards */
  --text-primary: #1e1b2e;     /* Near-black text */
  --text-secondary: #6b6580;   /* Muted purple-gray */
  --purple-400: #a78bfa;
  --purple-600: #7c3aed;
  --primary: #7c3aed;
  --gradient-1: linear-gradient(135deg, #7c3aed, #a78bfa);
  --border: #e8e5f0;
  --border-light: #f0edf5;
  --radius: 16px;
  --radius-pill: 50px;
  --font-body: 'Inter', 'Noto Sans KR', sans-serif;
}
```

### Dark Theme (default — DADA/Fintech)
```css
:root {
  --bg-primary: #0a0618;
  --bg-secondary: #100b24;
  --bg-card: rgba(124, 58, 237, 0.06);
  --bg-card-hover: rgba(124, 58, 237, 0.12);
  --purple-400: #a78bfa;
  --purple-500: #8b5cf6;
  --purple-600: #7c3aed;
  --text-primary: #f8fafc;
  --text-secondary: #94a3b8;
  --text-muted: #64748b;
  --border: rgba(124, 58, 237, 0.15);
  --gradient-1: linear-gradient(135deg, #7c3aed, #a78bfa, #7c3aed);
  --gradient-hero: linear-gradient(180deg, #0a0618 0%, #140b2e 50%, #0a0618 100%);
  --radius: 16px;
  --radius-sm: 10px;
  --shadow: 0 4px 30px rgba(124, 58, 237, 0.1);
  --shadow-glow: 0 0 60px rgba(124, 58, 237, 0.15);
  --transition-smooth: 0.6s cubic-bezier(0.25, 0.46, 0.45, 0.94);
}
```

### Monochrome Light Theme (Hermes Agent style)
For sites that want a minimal white/gray aesthetic (developer tools, CLI products, documentation-heavy SaaS):

```css
:root {
  --bg-white: #ffffff;
  --bg-gray-50: #f9fafb;
  --bg-gray-100: #f3f4f6;
  --bg-gray-200: #e5e7eb;
  --bg-gray-900: #111827;
  --text-primary: #111827;
  --text-secondary: #4b5563;
  --text-muted: #9ca3af;
  --border: #e5e7eb;
  --accent: #7c3aed;
  --accent-hover: #6d28d9;
  --accent-light: #f5f3ff;
  --radius: 8px;
  --shadow-sm: 0 1px 2px rgba(0,0,0,0.05);
  --shadow-md: 0 4px 6px rgba(0,0,0,0.07);
}
```

**Key differences from dark theme:**
- No gradient hero backgrounds — solid white or `linear-gradient(180deg, #ffffff, #f9fafb)`
- Cards use `1px solid #e5e7eb` border instead of purple-tinted borders
- SVG icons use category-specific colors (payment=purple, global=teal, AI=amber)
- Sections use `bg-gray-50` (light gray) for visual separation instead of purple gradients
- Adds `.btn-white` class for buttons on dark backgrounds
- All animations removed (static design by default; no scroll reveal, count-up, or parallax)

### Dark Mode toggle (`html.dark`)
- Override all `--bg`, `--bg-card`, `--text-*`, `--border-*` variables
- Backgrounds go dark (#0f0b1a), text goes light (#f0edf5)
- Purple lightens: `--purple-400: #a78bfa` stays, `--purple-50: #1a1530`
- Shadows darken (`rgba(0,0,0,0.3)` instead of `rgba(124,58,237,0.08)`)

Toggle via `<html class="dark">` — the dark mode stylesheet is a large block of `html.dark .selector { ... }` overrides.

## Key Components

### 1. Hero Section
- **Badge**: Pill-shaped with animated dot (`pulse-dot` animation)
- **Headline**: Large (64px), bold (900), negative letter-spacing
- **Gradient text**: `.gradient-text` with `background-clip: text`
- **CTA buttons**: Primary (gradient purple) + Secondary (white with border)
- **Stats bar**: 4 numbers with gradient text, separated by `border-top`
### 2. Dashboard Preview Card

White card with:
- **Header**: MacOS-style dots (red/yellow/green) + "● LIVE" badge
- **KPI Row**: 4 metrics in flex row
- **Chart + Image**: Side-by-side flex layout:
  - Left: bar chart grid (7 columns, height varies)
  - Right: testimonial card with person image, name, quote
- **Transaction List**: Rows with method icon, name, detail, amount

### 3. Interactive Dashboard Demo (Live Data Simulation)

For a more engaging experience, build a fully interactive dashboard mockup that simulates real-time data:

**Structure:**
```
.dashboard-mockup
  ├── .dashboard-header (MacOS dots + title + "🔴 Live" badge)
  ├── .dashboard-body
  │   ├── .dashboard-kpis (4 KPI cards: 승인율, 일일금액, 결제건수, 처리시간)
  │   ├── .dashboard-main (two-column: chart + tx log)
  │   │   ├── .dashboard-chart (animated bar chart)
  │   │   └── .dashboard-txlog (live transaction feed)
  │   └── .tx-routing (Intelligent Routing info box)
```

**Live Transaction Feed (JS):**
```javascript
const txLog = document.getElementById('txLog');
const txRoute = document.getElementById('txRoute');

// Data pools for random generation
const countries = ['🇰🇷', '🇺🇸', '🇯🇵', '🇩🇪', '🇬🇧', '🇸🇬', '🇫🇷', '🇨🇳'];
const pgs = { '🇰🇷': '토스페이', '🇺🇸': 'Stripe', '🇯🇵': 'Konbini', /* ... */ };
const amounts = { '🇰🇷': ['₩12,000','₩45,000'], '🇺🇸': ['$49.00','$129.00'], /* ... */ };
const statuses = ['success','success','success','success','pending'];

function makeNewTx() {
  const c = countries[Math.floor(Math.random() * countries.length)];
  const pg = pgs[c];
  const amt = amounts[c][Math.floor(Math.random() * amounts[c].length)];
  const st = statuses[Math.floor(Math.random() * statuses.length)];
  const stLabel = st === 'success' ? '✅ 승인' : st === 'pending' ? '⏳ 처리중' : '❌ 실패';

  const tx = document.createElement('div');
  tx.className = 'tx-entry';
  tx.innerHTML = `<span class="tx-country">${c}</span>...`;

  // Keep max 5 entries, new one at top
  const entries = txLog.querySelectorAll('.tx-entry');
  if (entries.length >= 5) entries[entries.length - 1].remove();
  txLog.insertBefore(tx, txRoute);
}
setInterval(makeNewTx, 3000);
```

Full reference with data pools and all patterns: `references/live-data-simulation.md`.

**Animated Chart Bars:**
```javascript
const chartBars = document.getElementById('chartBars');
setInterval(() => {
  chartBars.querySelectorAll('.chart-bar').forEach(bar => {
    bar.style.height = (20 + Math.floor(Math.random() * 80)) + '%';
  });
}, 4000);
```

**Key CSS for dashboard mockup:**
- `.dashboard-mockup`: fixed width (900px max), rounded border, dark glass background (`rgba(16,11,36,0.8)`), backdrop-filter blur
- `.dashboard-kpis`: CSS grid (auto-fit, minmax 180px), gradient text on values
- `.tx-entry`: flex row with slide-in animation (`txSlide` keyframe)
- `.tx-routing`: cyan-tinted info box showing active routing decision

### 4. Global Network SVG Map

For fintech platforms that want to emphasize global reach, add an SVG world map with animated connection routes:

**Structure:**
```html
<section class="map-section">
  <div class="section-pattern teal"></div>
  <div class="container">
    <div class="section-label">🌍 Global Network</div>
    <h2>DADA 글로벌 결제 네트워크</h2>
    <p class="section-subtitle">Subtitle about global reach</p>

    <div class="map-container">
      <svg class="map-svg" viewBox="0 0 800 400">
        <!-- Continent outlines (simplified bezier paths) -->
        <path class="map-country" d="M 80 80 Q 120 60 180 70 ..."/>
        <!-- Active country highlight -->
        <path class="map-country active" d="M 480 60 Q 510 55 ..."/>

        <!-- Pulse dots on major cities -->
        <circle cx="500" cy="70" r="4" fill="#06b6d4" class="map-pulse"/>

        <!-- Animated route lines -->
        <path class="map-route purple" d="M 490 70 Q 350 40 140 95"/>
      </svg>

      <!-- Stats below map -->
      <div class="map-stats">
        <div class="map-stat">
          <div class="number" id="liveTxCount">1,247</div>
          <div class="label">초당 결제 건수</div>
        </div>
      </div>
    </div>
  </div>
</section>
```

**CSS for SVG map:**
```css
.map-country {
  fill: rgba(124,58,237,0.08);
  stroke: rgba(124,58,237,0.2);
  stroke-width: 0.5;
  transition: all 0.3s;
  cursor: pointer;
}
.map-country:hover {
  fill: rgba(124,58,237,0.25);
  stroke: var(--purple-400);
  stroke-width: 1;
}
.map-country.active {
  fill: rgba(6,182,212,0.2);
  stroke: #06b6d4;
  stroke-width: 1;
}

/* Pulsing dot animation */
.map-pulse { animation: mapPulse 2s ease-in-out infinite; }
@keyframes mapPulse {
  0%, 100% { opacity: 0.3; r: 3; }
  50% { opacity: 0.8; r: 5; }
}

/* Animated dashed route lines */
.map-route {
  stroke-dasharray: 6 4;
  stroke-width: 1.5;
  fill: none;
  animation: dashMove 1s linear infinite;
}
@keyframes dashMove { to { stroke-dashoffset: -10; } }
.map-route.purple { stroke: rgba(124,58,237,0.4); }
.map-route.teal { stroke: rgba(6,182,212,0.4); }
.map-route.amber { stroke: rgba(245,158,11,0.4); }
```

**Continent shape tips:** Use `Q` (quadratic bezier) curves for simplified continent outlines rather than complex path data. Keep the map stylized/abstract, not geographically precise. Label key countries with `<text>` elements.

**Stats color:** Use dual-gradient for map stats to tie into the theme:
```css
.map-stat .number {
  background: linear-gradient(135deg, #06b6d4, #7c3aed);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}
```

Full implementation with all continent shapes and routes: `references/dashboard-map-patterns.md`.

## Typography Scale
```css
position: sticky;
top: 57px;  /* Below fixed nav */
z-index: 999;
background: rgba(255,255,255,0.95);
backdrop-filter: blur(16px);
```
- Buttons: icon + text, 12px border-radius, hover lift effect
- Active state: white bg + purple border + subtle shadow
- Scroll-aware active detection via `IntersectionObserver` or `scroll` event
- Mobile: horizontal scroll (overflow-x: auto, no scrollbar)

### 4. Feature Grid
- 3-column grid (auto-fit, minmax 320px)
- Cards: white bg, 18px radius, 40px padding
- Hover: translateY(-6px), shadow-lg, purple border
- Gradient overlay effect via `::before` pseudo-element (0→100% height on hover)

### 5. Pricing Cards
- 3-column grid (auto-fit, minmax 300px)
- **Toggle**: Monthly/Yearly pill toggle with active state
- **Featured card**: `scale(1.03)`, purple border, "🔥 인기" badge positioned at top
- **Price switching**: `data-monthly`/`data-yearly` attributes → JS reads and swaps innerHTML

### 6. Comparison Table (Pricing)
```css
display: grid;
grid-template-columns: 2fr 1fr 1fr 1fr;
```
- Gradient header row
- Check (✓) / Cross (✗) indicators with color
- Hover highlight on rows
- Total row at bottom with gradient background

### 7. PG Integration Chips
- Pill-shaped `<span>` elements with white bg, border, shadow
- Wrapped in centered flex container with wrap

### 9. CTA Section
- Large heading (48px), subtitle, two CTAs
- Radial gradient overlay via `::before`

### 10. Quick Start Section (5-Step Pattern)

For developer-facing products, add a step-by-step Quick Start section with code blocks. Modeled after Hermes Agent's structure:

```html
<section id="quickstart">
  <div class="max-w-7xl">
    <h2 class="section-title">5분이면 시작 완료</h2>
    <p class="section-subtitle">사전 요구사항 없음. 바로 시작.</p>
    <div class="qs-list">
      <!-- Step 1 -->
      <div class="qs-step">
        <div class="qs-num">1</div>
        <div class="qs-content">
          <h3>단계 제목</h3>
          <div class="qs-code">
            <div class="comment"># 설명 주석</div>
            <div class="cmd">실행 명령어</div>
          </div>
          <p>단계 설명</p>
        </div>
      </div>
    </div>
  </div>
</section>
```

**CSS for Quick Start:**
```css
.qs-list { max-width: 680px; margin: 48px auto 0; display: flex; flex-direction: column; gap: 32px; }
.qs-step { display: flex; gap: 24px; align-items: flex-start; }
.qs-num { flex-shrink: 0; width: 40px; height: 40px; border-radius: 50%;
  background: #111827; color: white; display: flex; align-items: center;
  justify-content: center; font-size: 14px; font-weight: 700; }
.qs-content { flex: 1; padding-top: 6px; }
.qs-content h3 { font-size: 16px; font-weight: 600; color: #111827; margin-bottom: 8px; }
.qs-content p { font-size: 14px; color: #6b7280; margin-top: 8px; }
.qs-code { background: #111827; border-radius: 8px; padding: 16px 20px;
  font-family: monospace; font-size: 13px; overflow-x: auto; }
.qs-code .comment { color: #6b7280; }
.qs-code .cmd { color: #22c55e; }
.qs-code .text { color: #e5e7eb; }
```

**Astro `{` and `}` escaping in code blocks:** When code blocks contain `{` or `}` characters inside HTML content, Astro's template parser interprets them as expression delimiters. Escape with HTML entities:
- `{` → `&lcub;`
- `}` → `&rcub;`

```astro
<!-- Wrong: Astro thinks {"email"} is a template expression -->
<div class="cmd">-d '{"email":"your@email.com"}'</div>

<!-- Correct: Use HTML entities -->
<div class="cmd">-d '&lcub;"email":"your@email.com"&rcub;'</div>
```

This applies to any code block content that contains `{...}` patterns — JSON, JavaScript objects, curl JSON payloads, etc.

### 11. Footer
- 4-column grid (2fr 1fr 1fr 1fr)
- Logo + description, Product/Resources/Company columns
- Social icons with hover effect

## Dark Mode Implementation

### Toggle Button (PGLayout.astro)
```javascript
const themeToggle = document.getElementById('themeToggle');
if (themeToggle) {
  // On load: check localStorage, then system preference
  const savedTheme = localStorage.getItem('theme');
  if (savedTheme === 'dark' || (!savedTheme && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
    document.documentElement.classList.add('dark');
    themeToggle.textContent = '☀️';
  }
  // On click: toggle html.dark, save preference
  themeToggle.addEventListener('click', () => {
    const isDark = document.documentElement.classList.toggle('dark');
    themeToggle.textContent = isDark ? '☀️' : '🌙';
    localStorage.setItem('theme', isDark ? 'dark' : 'light');
  });
}
```

### CSS Architecture for Dark Mode
A single large block at the bottom of the stylesheet:
```css
html.dark { --bg: #0f0b1a; }  /* Override CSS variables at root */
html.dark body { ... }
html.dark nav { ... }
html.dark .feature-card { background: var(--bg-card); }
/* etc — one selector per component that differs from light mode */
```

## Brand Accent System (Per-Category Colors)

For fintech/SaaS pages with many feature cards, assign each category a distinct accent color that appears on the icon. This creates visual hierarchy without changing the card layout.

### CSS Variables
```css
:root {
  --accent-payment: #7c3aed;      /* Purple — core payments */
  --accent-global: #06b6d4;        /* Teal — global/network */
  --accent-ai: #f59e0b;            /* Amber — AI/ML features */
  --accent-subscription: #10b981;  /* Green — recurring */
  --accent-recovery: #ec4899;      /* Pink — recovery/retry */
  --accent-analytics: #f59e0b;     /* Amber — analytics */
  --accent-security: #10b981;      /* Green — security */
  --accent-api: #3b82f6;           /* Blue — API/developer */
  --accent-vault: #8b5cf6;         /* Purple-light — vault */
  --accent-verify: #14b8a6;        /* Teal-dark — verification */
  --accent-fraud: #ef4444;         /* Red — fraud detection */
  --accent-cost: #f97316;          /* Orange — cost/observability */
  --accent-escrow: #a855f7;        /* Purple-pink — escrow */
}
```

### nth-Child Color Mapping
Apply colors to `.feature-icon` based on card position in the grid:
```css
.feature-card:nth-child(1) .feature-icon { color: var(--accent-payment); }
.feature-card:nth-child(2) .feature-icon { color: var(--accent-global); }
.feature-card:nth-child(3) .feature-icon { color: var(--accent-ai); }
/* ... map all 12 positions */
```

Each grid restarts `nth-child` counting independently, so separate `.features-grid` sections (features, hyperswitch, developers) each get their own sequence.

### Section Background Patterns
Add subtle radial gradient orbs as section-specific background decorations:
```css
.section-pattern {
  position: absolute; inset: 0; pointer-events: none; overflow: hidden;
}
.section-pattern::before {
  content: ''; position: absolute; width: 600px; height: 600px;
  border-radius: 50%; opacity: 0.04;
}
.section-pattern.purple::before { background: radial-gradient(circle, #7c3aed, transparent); top: -200px; right: -200px; }
.section-pattern.teal::before { background: radial-gradient(circle, #06b6d4, transparent); bottom: -200px; left: -200px; }
```

Usage:
```html
<section class="dashboard-section">
  <div class="section-pattern teal"></div>
  <!-- section content -->
</section>
```

## Motion & Interaction System

A layered animation system for premium SaaS landing pages. Every effect uses vanilla CSS+JS (no library dependency) — adds ~2KB to bundle.

### 1. Scroll Reveal (IntersectionObserver)

```css
/* CSS Custom Properties */
--transition-smooth: 0.6s cubic-bezier(0.25, 0.46, 0.45, 0.94);

/* Reveal base */
.reveal {
  opacity: 0;
  transition: all var(--transition-smooth);
}
.reveal-up { transform: translateY(60px); }
.reveal-left { transform: translateX(-60px); }
.reveal-right { transform: translateX(60px); }
.reveal-scale { transform: scale(0.9); }
.reveal.revealed {
  opacity: 1;
  transform: translate(0, 0) scale(1);
}
```

```javascript
// One observer, all .reveal elements
const revealObserver = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      entry.target.classList.add('revealed');
      revealObserver.unobserve(entry.target); // fire once
    }
  });
}, {
  threshold: 0.1,
  rootMargin: '0px 0px -60px 0px' // trigger slightly before visible
});

document.querySelectorAll('.reveal').forEach(el => revealObserver.observe(el));
```

**Usage pattern — hierarchical sections:**
```html
<section id="features">
  <div class="section-label reveal reveal-up">🚀 Core Features</div>
  <h2 class="section-title reveal reveal-up" style="transition-delay:0.1s">타이틀</h2>
  <p class="section-subtitle reveal reveal-up" style="transition-delay:0.2s">설명</p>
  ...
</section>
```

**Transition delays should form a sequence:** label (0s) → title (0.1s) → subtitle (0.2s) → CTA/content (0.3s+)

### 2. Staggered Grid Entries

For grids of cards/chips, add delays so items enter in sequence, creating a cascade effect:

```css
/* 0.08s stagger — up to 12 children */
.reveal-stagger > .reveal:nth-child(1) { transition-delay: 0s; }
.reveal-stagger > .reveal:nth-child(2) { transition-delay: 0.08s; }
.reveal-stagger > .reveal:nth-child(3) { transition-delay: 0.16s; }
/* ...up to nth-child(12): 0.88s */
```

```html
<div class="features-grid reveal-stagger">
  <div class="feature-card reveal reveal-up">Card 1</div>
  <div class="feature-card reveal reveal-up">Card 2</div>
  ...
</div>
```

**Stagger values by grid size:**
| Grid size | Delay per item | Total duration |
|-----------|---------------|----------------|
| 12 items (features) | 0.08s | ~0.88s |
| 6 items (small grid) | 0.10s | ~0.60s |
| 14 items (PG chips) | 0.05s | ~0.70s |
| 3 items (pricing) | 0.12s | ~0.36s |

### 3. Stats Count-Up Animation

Make large numbers animate from 0 to their target value when scrolled into view.

**HTML:** Use data attributes for configuration, initial text = "0":
```html
<div class="hero-stat">
  <div class="number" data-count="500" data-suffix="+">0</div>
  <div class="label">기업 고객</div>
</div>
<div class="hero-stat">
  <div class="number" data-prefix="₩" data-count="1.2" data-suffix="조">0</div>
  <div class="label">월 결제 처리</div>
</div>
```

**JavaScript count-up function:**
```javascript
function animateCountUp(el) {
  const target = parseFloat(el.dataset.count) || 0;
  const prefix = el.dataset.prefix || '';
  const suffix = el.dataset.suffix || '';
  const duration = 2000; // ms
  const steps = 60;
  const increment = target / steps;
  let step = 0;

  const formatNumber = (num) => {
    if (Number.isInteger(target)) return Math.floor(num).toString();
    const decimals = (target.toString().split('.')[1] || '').length;
    return num.toFixed(decimals);
  };

  const timer = setInterval(() => {
    step++;
    const current = Math.min(increment * step, target);
    el.textContent = prefix + formatNumber(current) + suffix;
    if (step >= steps) {
      el.textContent = prefix + formatNumber(target) + suffix;
      clearInterval(timer);
    }
  }, duration / steps);
}

// Trigger on scroll via IntersectionObserver
const statNumbers = document.querySelectorAll('.hero-stat .number');
const countObserver = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting && entry.target.dataset.count) {
      animateCountUp(entry.target);
      countObserver.unobserve(entry.target);
    }
  });
}, { threshold: 0.5 });

statNumbers.forEach(el => countObserver.observe(el));
```

**Supported pattern types:**
| Format | data-count | data-prefix | data-suffix |
|--------|-----------|-------------|-------------|
| `500+` | 500 | (empty) | + |
| `99.99%` | 99.99 | (empty) | % |
| `₩1.2조` | 1.2 | ₩ | 조 |
| `150` | 150 | (empty) | (empty) |

### 4. Navbar Scroll Shrink

```css
nav {
  transition: padding 0.3s ease, background 0.3s ease, box-shadow 0.3s ease;
}
nav.scrolled {
  padding: 8px 0;
  background: rgba(10, 6, 24, 0.95);
  box-shadow: 0 4px 30px rgba(124, 58, 237, 0.08);
}
```

```javascript
const nav = document.querySelector('nav');
window.addEventListener('scroll', () => {
  nav.classList.toggle('scrolled', window.scrollY > 80);
}, { passive: true });
```

For a direction-aware nav (hide on scroll down, show on scroll up):
```javascript
let lastScrollY = 0;
window.addEventListener('scroll', () => {
  const current = window.scrollY;
  nav.classList.toggle('nav-hidden', current > lastScrollY && current > 200);
  nav.classList.toggle('scrolled', current > 80);
  lastScrollY = current;
}, { passive: true });
```

### 5. Enhanced Card Hover Effects

#### Gradient Glow Border
```css
.feature-card {
  position: relative;
  transition: all 0.4s cubic-bezier(0.25, 0.46, 0.45, 0.94);
  will-change: transform;
}
.feature-card::after {
  content: '';
  position: absolute;
  inset: -1px;
  border-radius: var(--radius);
  background: var(--gradient-1);
  opacity: 0;
  z-index: -1;
  transition: opacity 0.4s ease;
  mask: linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0);
  mask-composite: exclude;
  -webkit-mask: linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0);
  -webkit-mask-composite: xor;
  padding: 1px;
}
.feature-card:hover::after { opacity: 0.6; }
```

#### Icon Bounce on Hover
```css
.feature-card:hover .feature-icon {
  animation: iconBounce 0.5s ease;
}
@keyframes iconBounce {
  0% { transform: scale(1); }
  30% { transform: scale(1.2) rotate(-5deg); }
  50% { transform: scale(1.15) rotate(3deg); }
  70% { transform: scale(1.05) rotate(-2deg); }
  100% { transform: scale(1) rotate(0deg); }
}
```

#### PG Chip Hover Lift + Glow
```css
.pg-chip {
  transition: all 0.3s cubic-bezier(0.25, 0.46, 0.45, 0.94);
}
.pg-chip:hover {
  transform: translateY(-2px) scale(1.05);
  box-shadow: 0 4px 20px rgba(124, 58, 237, 0.15);
}
```

#### CTA Button Ripple
```css
.btn-primary {
  position: relative;
  overflow: hidden;
}
.btn-primary::after {
  content: '';
  position: absolute;
  top: 50%;
  left: 50%;
  width: 0; height: 0;
  border-radius: 50%;
  background: rgba(255,255,255,0.15);
  transition: width 0.6s ease, height 0.6s ease, top 0.6s ease, left 0.6s ease;
}
.btn-primary:hover::after {
  width: 300px;
  height: 300px;
  top: -100px;
  left: -100px;
}
```

#### Pricing Featured Card Glow
```css
.pricing-card.featured:hover {
  box-shadow: 0 0 40px rgba(124, 58, 237, 0.2), var(--shadow);
  border-color: var(--purple-400);
}
```

### 6. Hero Orbs Mouse Parallax

For hero sections with floating gradient orbs:

```javascript
const hero = document.querySelector('.hero');
if (hero) {
  const orbs = hero.querySelectorAll('.orb');
  hero.addEventListener('mousemove', (e) => {
    const rect = hero.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    orbs.forEach((orb, i) => {
      const speed = (i + 1) * 15;
      orb.style.transform = `translate(${x * speed}px, ${y * speed}px)`;
    });
  });
  hero.addEventListener('mouseleave', () => {
    orbs.forEach(orb => orb.style.transform = '');
  });
}
```

The float animation (CSS keyframes) stays active as the base animation; the parallax adds subtle mouse-driven offset on top.

### 7. Section Transitions

Add subtle background transitions when entering each section:
```css
section {
  transition: background 0.8s ease;
  position: relative;
}
```

### Implementation Checklist

When adding motion to an existing landing page:

1. **CSS**: Add `:root { --transition-smooth: ... }` → `.reveal` class system → stagger rules → navbar scroll → hover effects
2. **HTML**: Add `reveal` + direction class to every block-level element (sections, cards, titles, chips)
3. **HTML**: Convert static stats to data-attribute pattern
4. **JS**: One script block: revealObserver + countObserver + nav scroll + parallax (if applicable)
5. **Verify**: Check that `opacity: 0` elements become visible on scroll, that count-ups animate exactly once, that the navbar shrinks past 80px scroll

### Pitfalls

1. **Astro CSS scoping with `<slot/>`**: When you put `<style>` in a **layout** component, Astro adds `data-astro-cid-*` scoping attributes to the CSS selectors AND the layout's own HTML elements. However, content passed through `<slot/>` from page components does NOT receive these scoping attributes — layout styles DON'T apply to page content by default. **Fix:** Add `is:global` to the layout `<style>` tag to make CSS apply globally:

   ```astro
   <style is:global>
     /* All selectors here apply globally */
     .features-grid { display: grid; }
   </style>
   ```

   **Diagnose with Playwright — check if CSS is actually rendering:**
   ```python
   from playwright.sync_api import sync_playwright
   
   with sync_playwright() as p:
       browser = p.chromium.launch(headless=True)
       page = browser.new_page(viewport={"width": 1440, "height": 900})
       page.goto("http://localhost:8080/payment/", wait_until="networkidle")
       
       # Method 1: Check computed styles of a specific element
       info = page.evaluate("""() => {
           const grid = document.querySelector('.features-grid');
           if (!grid) return 'GRID NOT FOUND';
           return window.getComputedStyle(grid).display;
       }""")
       print(f"Grid display: {info}")  # Expects 'grid', got 'block' = scoping issue
       
       # Method 2: Check card styling
       card = page.evaluate("""() => {
           const card = document.querySelector('.feature-card');
           if (!card) return 'CARD NOT FOUND';
           const s = window.getComputedStyle(card);
           return { padding: s.padding, border: s.border, display: s.display };
       }""")
       print(card)  # Empty padding/border = CSS not applied
       
       browser.close()
   ```

   **Check built CSS for scoping attributes:**
   ```bash
   # Scoped CSS has [data-astro-cid-*] on every selector
   # Global CSS has plain selectors
   grep -c 'data-astro-cid-' dist/assets/*.css
   # > 0 means scoping is active on that file
   # After 'is:global' fix, should be 0
   ```
   
   **Alternative:** Import an external `.css` file which is always global.
2. **Transition delay on inline styles**: The `transition-delay` values in `style="..."` attributes override the stagger — don't apply both `reveal-stagger` + per-element `style="transition-delay:..."` on the same element.
3. **Count-up fires multiple times**: Use `countObserver.unobserve(entry.target)` after triggering, or check `entry.target.dataset.count` presence to guard.
4. **Navbar z-index**: Keep nav at `z-index: 1000` so scroll shadow doesn't clip behind sections.
5. **Hero parallax mobile**: On touch devices, `mousemove` never fires. The parallax degrades gracefully (no effect) — the base float animation still plays.

## Font Stack
```html
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=Noto+Sans+KR:wght@300;400;500;600;700;800;900" rel="stylesheet">
body { font-family: 'Inter', 'Noto Sans KR', -apple-system, sans-serif; }
```

## Button Hierarchy
| Class | Style | Use Case |
|-------|-------|----------|
| `.btn-primary` | Gradient purple bg, white text, shadow | Primary CTA |
| `.btn-secondary` | White bg, purple text, border | Secondary action |
| `.btn-outline` | Transparent, border, muted text | Tertiary / "View all" |
| `.btn-lg` | Larger padding/font | Hero CTAs |

## Layout Defaults

### Content Alignment
- All section content should be **center-aligned** by default: headings, feature cards, pricing cards, PG chips, and CTA sections.
- Card text (h3, p) within `.feature-card` and `.pricing-card` should use `text-align: center` — do NOT default to left-aligned.
- The dashboard/card preview section is the **only** exception (it uses left-aligned for chart labels and transaction rows).
- Apply `justify-content: center` to flex containers and `text-align: center` to section titles/subtitles globally.

### Section Spacing
- Desktop: `section { padding: 120px 0 }`
- Tablet (≤768px): `section { padding: 60px 0 }`
- Mobile (≤480px): `section { padding: 50px 0 }`
- Feature grid gap: 28px desktop → 14px mobile
- Hero stats gap: 80px → 30px → 20px

## Typography Scale
| Element | Size | Weight | Text Align |
|---------|------|--------|------------|
| Hero h1 | 64px | 900 | Center |
| Hero p | 18px | 400 | Center |
| Section title | 44px | 800 | Center |
| Section subtitle | 17px | 400 | Center |
| Feature card h3 | 20px | 700 | Center |
| Feature card p | 14px | 400 | Center |
| Price | 46px | 900 | Center |
| CTA h2 | 48px | 900 | Center |

## Mobile Optimization (Three Breakpoints)

### 768px Breakpoint (Tablet)
- Features/pricing grids collapse to 1 column
- Hero h1 reduces to 36px
- Navigation links hidden, hamburger shown
- Theme toggle hidden on mobile
- Footer grid collapses to single column

### 480px Breakpoint (Phone) — Dedicated Mobile View
This requires a separate `@media (max-width: 480px)` block AFTER the 768px block to override tablet values further:

```css
@media (max-width: 480px) {
  /* Compact hero */
  .hero { padding: 110px 0 40px; }
  .hero h1 { font-size: 28px; }
  .hero p { font-size: 14px; margin-bottom: 24px; }
  .hero-badge { font-size: 12px; padding: 6px 14px; }
  .hero-ctas { flex-direction: column; }
  .hero-ctas .btn { width: 100%; max-width: 280px; }

  /* Tightened stats */
  .hero-stats { gap: 20px; margin-top: 40px; }
  .hero-stat .number { font-size: 24px; }
  .hero-stat .label { font-size: 12px; }

  /* Dashboard card compact */
  .hero-preview-card { padding: 12px; border-radius: 12px; }
  .preview-kpi-row { gap: 8px; }
  .kpi-value { font-size: 15px; }
  .preview-chart { height: 60px; gap: 6px; }

  /* Compact cards */
  .feature-card { padding: 20px 16px; border-radius: 12px; }
  .feature-icon { width: 44px; height: 44px; font-size: 20px; margin-bottom: 14px; }
  .feature-card h3 { font-size: 16px; }
  .feature-card p { font-size: 13px; }
  .pricing-card { padding: 28px 20px; }
  .pricing-card .price { font-size: 34px; }

  /* Compact footer */
  .footer-col h4 { font-size: 13px; }
  .footer-col a { font-size: 13px; }
}
```

**Key mobile-first rules:**
- Always design desktop-first (easier to collapse than to expand), then add 480px overrides
- Section titles ≤24px on phone, ≤30px on tablet, 44px on desktop
- CTA buttons should be full-width on mobile (`max-width: 280px`)
- Test every section at 375px viewport width (iPhone SE) — the most constrained size
- Comparison tables need `overflow-x: auto` on mobile to scroll horizontally

## Hero Image + Testimonial Pattern

A common SaaS pattern: place a person image (testimonial/trust element) beside the dashboard preview chart.

```html
<div class="preview-float-row">
  <div class="preview-chart-col">
    <!-- Bar chart -->
  </div>
  <div class="hero-image-col">
    <div class="hero-image-card">
      <img src="/payment/images/person.jpg" alt="고객" class="hero-woman-img" />
      <div class="hero-image-badge">
        <span class="check-badge">✓</span>
        <div><strong>이름</strong> 직함</div>
      </div>
      <div class="hero-image-quote">"한 줄 후기"</div>
    </div>
  </div>
</div>
```

**Mobile:** The `preview-float-row` switches to `flex-direction: column` at ≤768px, and the image column gets `max-width: 160px` centered at ≤480px.

## Dark Mode Implementation

```bash
# Build
npx astro build

# Deploy
cp -r dist/* /var/www/privseai/astro-payment/
```

Caddy config serves `/payment/*` from `/var/www/privseai/astro-payment/` with `file_server`.

## Design Analysis & Site Restructure Planning

When a user asks to restructure an existing landing page to match a reference site's design, follow this methodology.

### Phase 1: Reference Site Audit

Capture the reference site's complete design system using Playwright:

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto("https://reference-site.example.com", wait_until="networkidle")
    page.wait_for_timeout(2000)
    page.screenshot(path="/tmp/audit/full.png", full_page=True)
    for i in range(5):
        page.evaluate(f"window.scrollTo(0, window.innerHeight * {i})")
        page.wait_for_timeout(500)
        page.screenshot(path=f"/tmp/audit/section_{i+1}.png", full_page=False)
    html = page.content()
    text = page.inner_text("body")
    browser.close()
```

### Phase 2: Design System Extraction

Document these from the reference: color palette (bg, text, accent, border), typography (font, size hierarchy, weight, alignment), spacing (section padding, card padding, gaps, max-width), component shapes (radius, button style, shadow), navigation style, section layout (flex/grid, columns), and animation level (present or static).

### Phase 3: Section-by-Section Structure Mapping

Map reference sections to target content preserving content priority and brand accent. If reference is monochrome, carry over target's brand color as the sole accent. Resize content blocks if reference has fewer items.

### Phase 4: Design System Translation

Translate reference Tailwind classes to exact CSS units:
- `text-4xl` = 36px, `text-5xl` = 48px, `text-6xl` = 60px
- `px-8 py-3` = `padding: 0.75rem 2rem`
- `rounded-lg` = 8px, `rounded-xl` = 12px
- `gap-8` = 2rem, `gap-6` = 1.5rem

### Phase 5: Create Task Plan

One task per section. Each task states: key changes (bg color, icon style, alignment, radius, animation removal), HTML structure pattern from reference, and target content to inject.

### Phase 6: Build & Verify

```bash
npm run build && cp -r dist/* /var/www/kbizhub/public/
```

Verify alignment, contrast, spacing, button shape, and mobile (375px) against reference screenshots.

### Reference File

The full analysis from this session (Hermes Agent to DADA restructuring) is documented in `references/hermes-agent-analysis.md`. Use it as a template for future work.

## Pitfalls (continued)
3. **Theme toggle visibility on mobile**: `.theme-toggle` is hidden at mobile (`display: none`). Mobile users can't switch themes — consider adding a toggle in the mobile menu if needed.
4. **Image loading**: Astro static build copies `public/` files directly. Images larger than ~100KB slow first paint. Optimize Unsplash downloads with width param (`?w=400&q=75`) for hero images.
5. **Sticky menu offset**: Section menu's `top: 57px` must match the fixed nav height. If nav padding changes, update this value.
6. **Flutter SPA route interception (when coexisting with Flutter root app)**: If the domain root serves a Flutter web app (`/`) and the Astro page is at `/payment/`, tapping a "결제" button in the Flutter app may silently fail. Flutter's client-side router intercepts `/payment` path changes and tries to resolve them internally — and fails since no Flutter route matches. The user stays on the home page.

   **Fix in Flutter code:** Use `dart:html`'s `window.location.href = '/payment/'` to force a full browser navigation that bypasses Flutter's router:
   ```dart
   import 'dart:html' as html;
   html.window.location.href = '/payment/';
   ```

   **Diagnosis:** Typing `https://privseai.com/payment/` directly in the address bar should show the Astro page correctly. If it does but in-app navigation doesn't work, this is the cause.
7. **Caddy file_server returns empty responses**: The Caddy `file_server` module can silently return HTTP 200 with `Content-Length: 0` for valid files on disk, even when the caddy user has read permissions. This appears to be a quirk of certain Caddy versions or build configurations. **Workaround:** Replace the Caddy `file_server` block with an nginx server on the same port, or proxy from Caddy to nginx:
   ```caddyfile
   kbizhub.com {
     reverse_proxy localhost:8080
   }
   ```
   ```nginx
   server {
     listen 8080;
     root /var/www/kbizhub/public;
     index index.html;
     rewrite ^/$ /payment/ permanent;
     location / { try_files $uri $uri/ =404; }
   }
   ```
   This pattern also lets you serve the site on a non-standard port (e.g., 8080) that Cloudflare can proxy to directly. Diagnose by checking `curl -v localhost:8080/path` — if you get 200 + empty body despite valid files, switch to nginx.
8. **Center alignment override**: If the user requests "가운데 정렬" (center align), check that ALL section content — not just headings — has `text-align: center`. Common misses: feature card descriptions (`p`), pricing card list items (`li`), PG integration chips, footer text, comparison table headers. Debug by grepping the built CSS: `grep -c 'text-align:left' dist/assets/*.css` should return 0.
8. **Mobile view broken after desktop-first design**: Always test at 375px width after designing at 1200px. Common mobile breakage points: hero CTA buttons overflow, dashboard card too wide, comparison table columns too narrow, section menu pills don't fit, stats wrap awkwardly. Apply the 480px breakpoint pattern (see Mobile Optimization section) as a checklist.
