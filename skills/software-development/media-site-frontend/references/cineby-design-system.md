# cineby.at Design System — Extracted via Playwright (2026-06-24)

## Color Palette

| Token | Value | Usage |
|-------|-------|-------|
| `--color-neo-bg` | `rgb(5, 7, 10)` / `hsl(228, 7%, 4%)` | Main background |
| `--color-neo-card` | `hsl(228, 7%, 8%)` | Card background |
| Body text | `rgb(238, 241, 246)` / `hsl(220, 14%, 95%)` | Default text |
| Muted text | `hsl(220, 14%, 50%)` | Secondary text |
| Border | `hsl(228, 7%, 14%)` / `rgba(255,255,255,0.1)` | Dividers, card borders |
| Card bg | `rgb(11, 15, 20)` | Movie card background (exact) |

## Typography

```css
font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', Roboto,
  'Helvetica Neue', Arial, sans-serif;
```

### Hero Title (exact computed values)
```
font-weight: 900 (black)
font-size: 48px (3rem → xl:text-5xl)
line-height: 48px (leading-[0.95])
letter-spacing: -1.44px (tracking-[-0.03em])
text-transform: uppercase
text-shadow: drop-shadow-[0_8px_24px_rgba(0,0,0,0.55)]
```

### Section Headings (exact computed values)
```
font-size: 24px (text-2xl)
font-weight: 600 (font-semibold)
color: white (plain white, NOT gradient — gradient is only for hero)
```

### "View all" link
```
font-size: 0.875rem (text-sm)
color: rgba(255,255,255,0.4)
hover: rgba(255,255,255,0.8)
```

## Layout

### Max width: 1440px
```css
.layout-container {
  width: 100%;
  max-width: 1440px;
  margin: 0 auto;
  padding-left: 1rem;
  padding-right: 1rem;
}
```

### Content Grid (exact)
```css
grid-template-columns: repeat(2, 1fr)    /* mobile */
  → repeat(3, 1fr)    /* sm (640px) */
  → repeat(4, 1fr)    /* md (768px) */
  → repeat(5, 1fr)    /* lg (1024px) */
  → repeat(6, 1fr);   /* xl (1280px) */
gap: 0.75rem → 1rem;  /* gap-3 md:gap-4 */
```

Cards show ~18 per section (3 rows × 6 cols on desktop).

### Section Heading Container (exact)
```css
display: flex;
align-items: center;
justify-content: space-between;
gap: 16px;
margin-bottom: 20px;  /* mb-5 */
```

## Movie Card (exact computed values)

### Link wrapper
```css
display: block;
border-radius: 0;
```

### Image Container
```css
aspect-ratio: 2 / 3;
border-radius: 10px;        /* ⚠️ NOT rounded-lg (8px)! Use rounded-[10px] */
overflow: hidden;
background: rgb(11, 15, 20); /* ⚠️ NOT bg-zinc-900. Exact: rgb(11,15,20) */
width: 200px;               /* at 1920px viewport, card width */
```

### Card Hover
```css
img:hover { transform: scale(1.05); }  /* transition: 300ms */
```

### Gradient filter overlay (on hover)
```css
background: linear-gradient(to bottom, transparent 0%, transparent 50%, rgba(5,7,10,0.7) 100%);
opacity: 0 → 1 on hover;
transition: opacity 300ms;
z-index: 1;
```

### Title overlay (on hover, slides up)
```css
position: absolute; bottom: 0; left: 0; right: 0;
padding: 12px;    /* p-3 */
transform: translateY(8px) → translateY(0) on hover;
opacity: 0 → 1 on hover;
transition: all 300ms;
z-index: 2;
```

### Rank Badge (cineby diamond/ribbon shape)
```css
position: absolute; left: 0; top: 0;
width: 30px;
height: 38px;
padding: 5px 2px 7px;
clip-path: polygon(0px 0px, 100% 0px, 100% 100%, 50% 85%, 0px 100%);
background: var(--color-primary, #fff);        /* white by default */
box-shadow: 0 4px 10px rgba(59,130,246,0.3);   /* blue glow */
```
Only shown for ranks 1-3. Shows rank number as `text-[9px] leading-tight`.

### Rating Badge (top-right corner)
```css
background: rgba(0, 0, 0, 0.7);
border-radius: 9999px;
padding: 0.15rem 0.5rem;
font-size: 0.75rem;
font-weight: 600;
color: #fbbf24;  /* yellow-400 */
```

## Header

```
position: absolute (overlaid on hero)
height: 68px mobile, 80px desktop
background: transparent (pointer-events: none on header, auto on inner)
```

### Top Scrim
```css
position: absolute; inset-x: 0; top: -1.5rem;
height: 9rem;
background: linear-gradient(to bottom, rgba(5,7,10,0.75) 0%, rgba(5,7,10,0.25) 50%, transparent 100%);
pointer-events: none;
```

### Nav Items
| Item | Icon | Type |
|------|------|------|
| Home | `<Home />` (lucide) | Internal link |
| API | `<Code2 />` | External link → vidking.net |
| Browse | `<Grid2X2 />` | Button (dock-browse-trigger) |
| Search | `<Search />` | Internal link |
| My Account | `<User />` | Button (glass-card-subtle avatar) |

### Nav link styles
```css
display: flex; align-items: center; gap: 0.375rem;  /* gap-1.5 */
padding: 0.375rem 0.5rem;  /* px-2 py-1.5 */
border-radius: 0.5rem;     /* rounded-lg */
font-size: 0.875rem;        /* text-sm */
color: white;
transition: all 200ms;
```

## Hero Banner (Swiper)

### Container
```
h-[80vh] min-h-[420px] md:h-[85vh]
```

### Slide Structure
```
swiper-slide
├── backdropWrap (parallax)
│   ├── picture > source (desktop: original) + img (mobile: w780)
│   ├── cornerGlow (radial blue at top center)
│   ├── topScrim (gradient to transparent)
│   └── vignette (radial ellipse at center)
└── content
    └── layout-container
        └── max-w-2xl
            ├── h2 (title, uppercase, font-black, tracking-[-0.03em])
            ├── meta row (rating + divider + year + divider + genres)
            ├── p (description, line-clamp-3, text-white/60)
            └── ctaRow (Play + See More buttons)
```

### Overlays
```css
/* Corner glow */
radial-gradient(ellipse 120% 70% at 50% 10%, rgba(59,130,246,0.15), transparent 70%)

/* Top scrim */
background: linear-gradient(to bottom, rgba(5,7,10,0.6) 0%, rgba(5,7,10,0.2) 50%, transparent 100%);

/* Vignette */
radial-gradient(ellipse at center, transparent 30%, rgba(5,7,10,0.4) 70%, rgba(5,7,10,0.85) 100%)
```

### Hero Buttons (exact computed values)

**Play button (primary)**:
```
display: flex; align-items: center; justify-content: center;
gap: 12px; height: 44px (h-11);
border-radius: 9999px (rounded-full);
padding: 10px 28px (px-7);
font-weight: 500 (font-medium);
font-size: 16px (text-base);
background: rgb(238, 241, 246) (#eef1f6);
color: rgb(5, 7, 10) (#05070a);
```

**See More button (secondary)**:
```
display: flex; align-items: center; justify-content: center;
gap: 12px; height: 46px (h-11);
border-radius: 9999px (rounded-full);
padding: 10px 24px (px-6);
font-weight: 500 (font-medium);
font-size: 16px (text-base);
background: rgba(24, 24, 24, 0.55);
color: rgb(238, 241, 246) (#eef1f6);
```

### Navigation
- **Arrows**: `position absolute left/right-4` top 50%, w-10 h-10 rounded-full, glass-card bg, flex items-center justify-center
- **Dots**: center bottom, flex gap-2. Active = `w-6 bg-white`, inactive = `w-2 bg-white/30`, h-2 rounded-full transition-all duration-300

## Glass Effects

```css
.glass-card {
  background: rgba(255, 255, 255, 0.05);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.1);
}
.glass-card-dark {
  background: rgba(5, 7, 10, 0.85);
  backdrop-filter: blur(24px);
  border: 1px solid rgba(255, 255, 255, 0.1);
}
.glass-card-subtle {
  background: rgba(255, 255, 255, 0.03);
  backdrop-filter: blur(8px);
  border: 1px solid rgba(255, 255, 255, 0.06);
}
```

## Image Proxy (wsrv.nl)

All TMDB images proxied through wsrv.nl for bandwidth savings:

| Endpoint | Quality | Use Case |
|----------|---------|----------|
| `w342` → wsrv q=50 | Small, fast | Cards/posters |
| `w780` → wsrv q=70 | Medium | Mobile hero backdrop |
| `original` → wsrv q=80 | Full quality | Desktop hero backdrop |

URL format:
```
https://wsrv.nl/?url=https%3A%2F%2Fimage.tmdb.org%2Ft%2Fp%2Fw342%2F<hash>.jpg&output=webp&q=50&n=-1
```

## Footer

Minimal design — no background, no border, centered text:
```css
border: 0;
background: transparent;
margin-top: 5rem;
```

Footer text:
```
This site does not store any files on our server, we only linked to the media which is hosted on 3rd party services.
contact@ontvkorea.com
```
