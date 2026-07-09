# Hermes Agent Design System Analysis

> Reference site: https://hermes-agent.org/ko/
> Date: 2026-05-20
> Analyzed for: DADA (kbizhub.com) restructuring
> Status: Restructuring implemented — see restructure outcome below

## Design Philosophy

**"Minimalist + Content First"**
- Tailwind CSS foundation, minimal custom theme
- White/gray monochrome palette
- Zero decorative elements, maximum content focus
- Developer-tool aesthetic (product is an open-source CLI)

## Color System

| Role | Color | Notes |
|------|-------|-------|
| Background | `#ffffff` (white) | Full white canvas |
| Section bg | `#f9fafb` (gray-50) | Subtle section separation |
| Accent section | `#111827→#1f2937` (gray-900→800) | Dark CTA gradient |
| Primary text | `#111827` (gray-900) | Headings |
| Body text | `#6b7280` (gray-500) / `#4b5563` (gray-600) | Copy |
| Muted text | `#9ca3af` (gray-400) | Meta info |
| Code bg | `#111827` | Dark code block |
| Code text | `#22c55e` (green-400) | Command highlight |
| CTA button | `bg-gray-900` + white text | Dark primary |

**Strategy:** Two-tone (white + gray-900) for everything. Zero brand color. Minimalism extreme.

## Typography

- **Font:** Inter (Google Font), system-ui fallback
- **Weights:** 300(Light), 400(Regular), 500(Medium), 600(SemiBold), 700(Bold), 800(ExtraBold)
- **Size hierarchy:**
  - Hero h1: `text-5xl md:text-6xl` (48px → 60px)
  - Section title: `text-3xl md:text-4xl` (30px → 36px)
  - Subtitle: `text-lg md:text-xl font-light` (18px → 20px, light weight)
  - Card heading: `text-base font-semibold` (16px)
  - Body: `text-sm` (14px) or `text-base` (16px)
  - Meta: `text-xs` (12px)
  - Code: `font-mono text-sm`

## Layout System

- **Max width:** `max-w-7xl` (1280px)
- **Padding:** `px-4 sm:px-6 lg:px-8` (responsive)
- **Grid patterns:**
  - Hero: flex col + `max-w-3xl` center
  - Hero stats: `grid grid-cols-2 md:grid-cols-4`
  - Feature cards: `grid md:grid-cols-3` (3 columns)
  - About: `grid md:grid-cols-2` (2 columns)
  - Quick Start: single column, 5 steps
  - Footer: `grid md:grid-cols-12` (product 4fr + 3 × 2fr)

## Component Design

### Feature Cards
- Background: `bg-gray-50` / `bg-white`
- Border: `1px solid #e5e7eb`
- Radius: `rounded-lg` (8px) or `rounded-xl` (12px)
- Icons: Simple monoline SVG (gray-900 stroke)
- Hover: Very subtle (nearly none)
- Padding: `p-6` ~ `p-8`

### Code Blocks
- Background: `bg-gray-900` (#111827)
- Text: commands `text-green-400` (#22c55e), comments `text-gray-400`
- Padding: `px-5 py-4`
- Radius: `rounded-lg` (8px)
- Font: `font-mono text-sm`

### Buttons
- **Primary:** `bg-gray-900 text-white rounded-lg px-8 py-3` → hover `bg-gray-100`
- **Outline:** `border border-gray-200 text-gray-700 rounded-lg px-6 py-3` → hover `bg-gray-50`
- **White (on dark):** `bg-white text-gray-900 rounded-lg px-8 py-4` → hover `bg-gray-100`

### Navigation
- Fixed position, glass effect (`backdrop-filter: blur(12px)`)
- Height: 64px (`h-16`)
- Background: `rgba(255,255,255,0.8)`
- On scroll: `background: rgba(255,255,255,0.95)`

## Page Structure (Top to Bottom)

```
Nav (fixed, glass, 64px)
├── Logo (text)
├── Links: 홈 기능 MLOps Quick Start GitHub
└── Language switcher

Hero (white → gray-50 gradient)
├── Badge: pill with accent border
├── h1: Large bold headline
├── Description
├── CTA buttons [Primary] [Secondary]
└── Stats grid: 4 columns

Tagline
├── Section title
└── Description centered

Feature Cards (3 col × 6)
├── 6 cards with SVG icons + category colors
└── Each: icon, title, description

Capabilities Table (2 col × N rows)
├── Category | Detail | ✓
└── 8 rows minimum

About (2 col)
├── "Product란?" heading
└── 2-column text

Dark Section
├── Accent section with dark gradient bg
├── Title + subtitle
└── 3 cards

Quick Start (5 steps)
├── ① → ② → ③ → ④ → ⑤
└── Numbered + code block + description

CTA (dark gradient)
├── Large heading
└── [Primary CTA →]

Footer
├── Brand + description (4fr)
├── 3 link columns (2fr each)
└── Copyright + Privacy/Terms
```

## Restructure Outcome (DADA Implementation)

The Hermes Agent structure was applied to DADA (kbizhub.com) with these adaptations:

### What Changed
| Section | DADA Before | DADA After (Hermes-style) |
|---------|-------------|---------------------------|
| **Theme** | Dark purple (#0a0618) | White/gray (#fff/#f9fafb) |
| **Hero** | Gradient + floating orbs | Grid pattern + minimal text |
| **Badge** | Purple pill | Same, but light bg |
| **Stats** | Gradient text | Solid dark text |
| **Cards** | 12 feature cards | 6 core cards (compressed) |
| **Icons** | Emoji (💳🌍🧠) | SVG line icons with category colors |
| **Capabilities** | None | 2-col table with 8 rows |
| **About** | None | "DADA란?" 2-column |
| **Quick Start** | None | 5 steps with code blocks |
| **JS** | Count-up, reveal, parallax | None (static) |

### What Was Kept
- DADA purple accent color (#7c3aed) for the logo mark
- Brand name "DADA" and core messaging
- All original content (rewritten into new structure)
- Hyperswitch Prism section in dark mode

### Pitfalls Encountered
1. **Astro `<style>` scoping** — Layout styles don't apply to `<slot/>` content. Fixed with `is:global`
2. **Cloudflare cache** — Old dark theme persisted through Cloudflare proxy. Fixed by setting Caddy to serve http://kbizhub.com:80 (HTTP) so Cloudflare can connect with Flexible SSL
3. **Caddy TLS** — Can't get Let's Encrypt certs for Cloudflare-proxied domains. Solution: `tls internal` or serve HTTP-only on port 80
4. **`{` and `}` in code blocks** — Astro parser treats them as template expressions. Escape with `&lcub;`/`&rcub;`
