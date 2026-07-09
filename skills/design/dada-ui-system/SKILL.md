---
name: dada-ui-system
description: >-
  DADA Universe / Privseai / KBIZ Hub UI design system. iOS-only aesthetic,
  exact replication of menu-1 design tokens. Not "inspired by" — pixel-for-pixel
  matching.
---

# DADA UI System

## Golden Rule

> **"Not inspired by menu-1. Exactly like menu-1."**

The user wants **iPhone/iOS style only**. Never introduce your own design ideas. If the user says "change this" and you don't have a menu-1 reference to copy from, ask for a screenshot or URL — do not invent.

## Brand Background (OKLch)

Extracted from `privseai.com/menu-1` live CSS. All values in OKLch for accuracy:

```css
:root {
  /* Background: warm sunrise yellow gradient */
  --bg-gradient: linear-gradient(180deg, oklch(92% 0.12 95), oklch(88% 0.14 85) 40%, oklch(90% 0.10 80) 70%, oklch(96% 0.04 85));

  /* Surface / glass */
  --surface:      oklch(100% 0 0 / 0.55);
  --surface-solid: oklch(100% 0 0);
  --glass-border: oklch(100% 0 0 / 0.7);

  /* Text */
  --fg:       oklch(32% 0.04 60);    /* #3e2723 */
  --muted:    oklch(42% 0.035 55);   /* #5d4037 */
  --dim:      oklch(54% 0.03 50);    /* #8d6e63 */

  /* Accent — purple-pink-blue heading gradient */
  --accent-start: oklch(55% 0.18 290);  /* #667eea */
  --accent-mid:   oklch(62% 0.20 340);  /* #f093fb */
  --accent-end:   oklch(58% 0.22 10);   /* #f5576c */
}
```

## Fallback HEX (safer for inline styles)

```css
--bg-1: #fef01b;  --bg-2: #f9d423;  --bg-3: #ffe082;  --bg-4: #fff8e1;
--text: #3e2723;  --text-dim: #5d4037;  --text-muted: #8d6e63;
--glass: rgba(255,255,255,0.6);
--glass-heavy: rgba(255,255,255,0.8);
--glass-border: rgba(255,255,255,0.7);
```

## Typography

- Font stack: `-apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", system-ui, sans-serif`
- Display: 34px / 700 weight / -0.5px tracking
- Body: 14–17px / 400–600 weight
- Clock: 72px / 200 weight / -3px tracking
- Icon label: 11px / 500 weight

## Icon Gradients (menu-1 exact colors)

Use `linear-gradient(145deg, ...)` — **145deg**, not 135deg.

| Class | Colors | Used For |
|-------|--------|----------|
| `.i-mastodon` | `#6364ff, #563acc` | Mastodon, privseai.com |
| `.i-dtube` | `#ff0000, #cc0000` | DTube |
| `.i-dada` | `#00d2ff, #3a7bd5` | DADA Main |
| `.i-hermes` | `#ff6b35, #ff8c42, #ff6b35` | Hermes (3-color) |
| `.i-live` | `#ff2d55, #ff3b30` | Live |
| `.i-shorts` | `#000, #ff0050, #00f2ea` | Shorts (3-color) |
| `.i-pay` | `#34c759, #30b350` | Pay |
| `.i-universe` | `#f093fb, #f5576c, #f093fb` | Universe (3-color) |
| `.i-shopping` | `#ff9500, #ff9f0a` | Shopping |
| `.i-tv` | `#48484a, #3a3a3c` | TV |
| `.i-dalink` | `#007aff, #0051d5` | DALink |
| `.i-bot` | `#af52de, #5856d6` | Bot |
| `.i-apps` | `#5ac8fa, #007aff` | Apps |
| `.i-puter` | `#8e8e93, #636366` | Puter |
| `.i-phone` | `#34c759, #28a745` | Call |
| `.i-mail` | `#007aff, #0051d5` | Mail |
| `.i-music` | `#ff2d55, #ff3b30` | Music |
| `.i-photos` | `#ff9f0a, #ffcc02` | Photos |
| `.i-safari` | `#007aff, #00a2ff` | Safari |
| `.i-settings` | `#8e8e93, #636366` | Settings |
| `.i-weather` | `#007aff, #00d2ff` | Weather |
| `.i-map` | `#34c759, #00a74f` | Map |
| `.i-bizhub` | `#667eea, #764ba2` | KBIZ Hub business directory |

## Icon Sizing

- Icon square: **62×62px**, border-radius **16px**
- Font inside icon: **28px** (emoji or letter)
- Box shadow: `0 4px 12px rgba(0,0,0,0.3)`
- Active state: `transform: scale(0.88)`
- Grid: **4 columns**, gap 16px 8px

## Glassmorphism Rules

| Element | Background | Backdrop | Border |
|---------|-----------|----------|--------|
| Search bar | `rgba(255,255,255,0.6)` | `blur(20px)` | `1px solid rgba(255,255,255,0.7)` |
| Section card | `rgba(255,255,255,0.55)` | `blur(20px)` | `1px solid rgba(255,255,255,0.7)` |
| Dock | `rgba(255,255,255,0.8)` | `blur(30px)` | `1px solid rgba(255,255,255,0.7)` |
| Modal | `rgba(255,255,255,0.92)` | `blur(30px)` | — |

- Border radius: **16px** for cards, **14px** for search bar, **30px** for dock
- Box shadow: `0 2px 20px rgba(0,0,0,0.08)` for cards

## Layout Posture

1. **iPhone frame** (390×844px) with dynamic island + home indicator for standalone pages
2. Full-bleed layout (no frame) for responsive/mobile-first pages
3. Status bar at top, dock at bottom (fixed)
4. 4-column icon grid for services section
5. 2-column widget cards below search
6. Large clock (72px) centered at top
7. Section headers with title + "more" link
8. Bottom dock pill: frosted glass, centered, 4 icons

## KBIZ Hub Architecture

- **Landing page** (`kbizhub.com` /): Full iOS home screen mockup (390×844 iPhone frame with dynamic island). Use `templates/ios-home-screen.html` as the canonical starting point. 4-column icon grid, widgets, frosted glass dock. NOT the business directory itself.
- **Business directory** (`kbizhub.com/biz`): The actual store/listing page. Data from `/data.json` with 226+ business listings.
- Navigation: Search bar, widget card, icon grid cell, AND dock icon ALL link to `/biz`.
- Widget shows live business count via XHR to `/data.json`.
- When applying JS-heavy design changes, ALWAYS verify the script parses cleanly (node -e "new Function(script)") — complex quoting in large JS objects breaks easily under chained patch operations.

## Pitfalls

- **SVG in EMOJI object**: When embedding SVG strings in JS object literals, single quotes (`'`) in path data or attribute values will break the JavaScript parser. Always use double quotes inside SVG (`stroke="#fff"`) and wrap the JS string in single quotes. Better yet, keep emojis as plain text unless the user specifically asks for SVG icons.
- **"Not inspired by"**: The user repeatedly corrected designs that were "inspired by" menu-1 but not exact. Always match pixel values exactly — size, shadow, color hex values, gradient angle. If unsure, navigate to the reference page and inspect the computed style.
- **Gradient angle**: menu-1 uses `145deg`, not `135deg`. Double-check this every time.
- **3-color gradients**: Some menu-1 icons use 3-stop gradients (`.i-uni`, `.i-dtube`, `.i-dada`, `.i-hermes`, `.i-shorts`). Support variable-length color arrays.
- **Patch tool fragility**: The `patch` tool can corrupt long lines with complex quoting. For large JS objects or SVG strings, prefer `write_file` with the complete file content over chained patches.

## Skill Assets

- `references/brand-spec.md` — Full brand color spec in OKLch (absorbed from `menu-1-brand`)
- `references/expose-right-panel.md` — Exposé transparent right-side sliding panel pattern (added 2026-06-12)
- `templates/ios-home-screen.html` — Canonical iOS home screen template for kbizhub.com landing page (390×844 iPhone frame, frosted glass, dock, widgets)
