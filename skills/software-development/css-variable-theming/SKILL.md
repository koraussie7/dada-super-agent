---
name: css-variable-theming
description: Use CSS custom properties (variables) for rapid theme switching, dark/light conversion, and brand color application across web projects.
version: 1.0.0
author: Hermes Agent
tags: [css, theming, design, frontend, web-development, color-scheme]
---

# CSS Variable Theming

Pattern for structuring CSS with `:root` variables so themes (dark/light, brand color changes) can be applied by editing only the variable block — no per-element style hunting.

## Why CSS Variables for Theming

- **Single point of change** — edit the `:root` block, every element updates
- **Dark→light conversion** — change a handful of variables, not hundreds of CSS rules
- **Brand color swaps** — customer asks for red instead of blue? Three variable changes.
- **User preference embedding** — save the user's color preference as brand colors, apply in one block

## CSS Variable Architecture

### Complete Variable Set

```css
:root {
  /* Brand palette */
  --palette-1: #e63946;       /* Primary accent */
  --palette-2: #c1121f;       /* Accent hover */
  --palette-3: #457b9d;       /* Secondary */
  --palette-4: #1d3557;       /* Dark */
  --palette-5: #f1faee;       /* Light tint */
  --palette-6: #f8f9fa;       /* Background light */
  --palette-7: #ffffff;       /* White */
  --palette-8: #ffffff;

  /* Semantic colors */
  --bg-primary: #ffffff;       /* Main page background */
  --bg-secondary: #f5f5f7;    /* Section background */
  --bg-card: #ffffff;          /* Card background */
  --bg-elevated: #fafafa;     /* Hover state */
  --text-primary: #1d1d1f;    /* Main text */
  --text-secondary: #6e6e73;  /* Muted text */
  --text-muted: #86868b;      /* Hint/footer text */
  --accent: var(--palette-1); /* Links, buttons */
  --accent-hover: var(--palette-2);
  --border-subtle: #e8e8ed;   /* Card borders */
  --border-medium: #d2d2d7;   /* Active borders */
  --danger: #e63946;
  --success: #2a9d8f;
  --warning: #e9c46a;

  /* Spacing / Radii */
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 16px;
  --radius-xl: 20px;

  /* Shadows */
  --shadow-card: 0 2px 10px rgba(0,0,0,0.04), 0 0 0 1px rgba(0,0,0,0.04);
  --shadow-elevated: 0 8px 30px rgba(0,0,0,0.08), 0 0 0 1px rgba(0,0,0,0.04);

  /* Font */
  --font-sans: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}
```

### Default Theme → Light Theme

The above variable block is a **light/Apple-minimal** theme:
- White backgrounds
- Dark near-black text (`#1d1d1f`)
- Subtle gray borders (`#e8e8ed`)
- Red accent (`#e63946`) — Korean-inspired

### Dark Theme Conversion

To convert from light to dark, change ONLY the `:root` block:

```css
:root {
  /* Palette stays the same */
  --palette-1: #e63946;

  /* Semantic colors → dark */
  --bg-primary: #070b16;
  --bg-secondary: #0b1020;
  --bg-card: #111827;
  --bg-elevated: #1a2332;
  --text-primary: #ffffff;
  --text-secondary: #a0aec0;
  --text-muted: #64748b;
  --border-subtle: #1e293b;
  --border-medium: #334155;

  /* Shadows → dark-adapted */
  --shadow-card: 0 1px 3px rgba(0,0,0,0.4), 0 1px 2px rgba(0,0,0,0.3);
  --shadow-elevated: 0 10px 25px -5px rgba(0,0,0,0.5), 0 4px 10px -6px rgba(0,0,0,0.4);
}
```

**No other CSS changes needed** — every element references these variables.

## Real-World Workflow

### When the User Says "Just Change the Colors"

This is a common request after building a site with one palette. The fix:

1. Identify the `:root` variable block (it should be the ONLY color source)
2. Ask the user which colors (or make a recommendation based on industry/site purpose)
3. Replace ONLY the variable values
4. Reload the page

### When the User Has a Specific Brand Color

If they provide a hex code (e.g., `#e63946` for Korean red):

```css
--palette-1: #e63946;
--palette-2: #c1121f;       /* Darker variant */
```

For the accent hover, darken by ~15%. For the secondary palette color, use the brand's complementary or related color.

### When the Theme Was Previously Dark

If the user says "go back to the first design" after a dark theme was applied:

1. Restore the original CSS variable block (keep a copy in the project)
2. The HTML structure and classes stay the same
3. Only `:root` values change

## Brand Name / Title Changes

When the user changes the brand name (e.g., "K-STORE" → "다다스토어"):

### Checklist of places to update

| Location | Example |
|----------|---------|
| `<title>` tag | `<title>다다스토어 — Korean Products</title>` |
| `<meta apple-mobile-web-app-title>` | `content="다다스토어"` |
| Header logo text | `<span class="logo-text">다다스토어</span>` |
| Header badge | `<span class="logo-badge">DADA</span>` |
| Header subtitle | `<span class="header-subtitle">Korean Products · K-Beauty</span>` |
| Footer text | `다다스토어 · Premium Korean Products` |
| Apple touch icon | Update the text character in the SVG data URI |
| OpenGraph title | Not applicable for static PHP sites — no OG tags |

### Pattern for Swift Renaming

Use `sed` or `patch` to rename across the file:

```bash
# Replace in title/tags
sed -i 's/K-STORE/다다스토어/g' /path/to/index.php
sed -i 's/K-BEAUTE/DADA/g' /path/to/index.php
```

Then update subtitle and footer manually (they contain more context).

## Pitfalls

- **CSS variables don't work in `calc()` in older browsers** — fine for modern browsers (Chrome 65+)
- **Don't mix variable and hardcoded colors** — defeats the purpose. Search for any hex colors outside `:root`
- **Variable names must be semantic, not literal** — `--text-primary` is good. `--white` is bad (you'd need to rename it when switching to dark mode)
- **The `header` background in dark themes uses `rgba(255,255,255,0.96)`** — when converting to light theme, change to `rgba(255,255,255,0.96)` (same value but for different reason: transparency shows the white background below). For dark themes, use `linear-gradient(180deg, var(--bg-secondary) 0%, var(--bg-primary) 100%)` or direct color.
- **Shadow colors need dark-theme adaptation** — the same shadow values that look subtle on white become invisible or harsh on black. Always adjust `--shadow-card` and `--shadow-elevated` when switching themes.

## Example: Dark → Light Conversion (Real Session)

Before (dark Miraon theme):
```
--bg-primary: #070b16
--bg-card: #111827
--text-primary: #ffffff
--accent: #2872fa (blue)
```

After (light Apple-style):
```
--bg-primary: #ffffff
--bg-card: #ffffff
--text-primary: #1d1d1f
--accent: #e63946 (red)
```

Plus header background changed from gradient to `rgba(255,255,255,0.96)` with backdrop blur. Shadow values adjusted from dark-optimized to light-optimized.
