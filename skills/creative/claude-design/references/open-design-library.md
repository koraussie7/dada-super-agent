# Open Design Library — Design Token Reference

The repository at `/root/open-design/` contains **152+ design systems** from real brands (Coinbase, Apple, Airbnb, Bento, Binance, BMW, Claude, etc.), each with:

| File | What it contains |
|------|-----------------|
| `DESIGN.md` | Design philosophy, color palette, typography, spacing, component rules, visual theme |
| `tokens.css` | CSS custom properties (`:root { ... }`) — exact colors, fonts, radii, shadows, spacing |
| `tailwind-v4.css` | Tailwind v4 theme configuration derived from tokens.css |
| `components.html` | Reference HTML fixture showing how components look with the design system applied |
| `design-tokens.json` | Machine-readable token values |

Also available: **30+ design templates** under `design-templates/` for decks, dashboards, email templates, landing pages, and more.

## How to Use

### 1. Choose a Design System

Browse available systems:
```bash
ls /root/open-design/design-systems/
```

Pick one that fits the project's industry and tone:

| Industry | Suggested System | Reason |
|----------|-----------------|--------|
| Fintech / Crypto / Finance | `coinbase`, `binance` | Trust-focused blue, professional, clean |
| E-commerce / Marketplace | `airbnb`, `apple` | Product-focused, polished |
| SaaS / Dashboard | `bento`, `linear`, `notion` | Clean layout, card-based |
| Enterprise / B2B | `cisco`, `cohere`, `clickhouse` | Professional, data-dense |
| Creative / Design | `claude`, `atelier-zero` | Minimal, aesthetic |
| Automotive / Luxury | `bmw`, `bugatti`, `bmw-m` | Bold, premium |

### 2. Extract Design Tokens

Read the key files:
```bash
# Read the design philosophy and token values
cat /root/open-design/design-systems/<name>/DESIGN.md
cat /root/open-design/design-systems/<name>/tokens.css

# See how components look with this system
cat /root/open-design/design-systems/<name>/components.html
```

### 3. Apply to Your Artifact

Copy the `:root { ... }` block from `tokens.css` verbatim into your artifact's first `<style>` block. Reference every value through `var(--name)` — never re-author brand colors inline.

Example — Coinbase tokens applied:
```css
:root {
  --bg: #ffffff;
  --surface: #eef0f3;
  --fg: #0a0b0d;
  --muted: #5b616e;
  --border: rgba(91, 97, 110, 0.2);
  --accent: #0052ff;
  --accent-hover: #578bfa;
  --radius-sm: 8px;
  --radius-md: 12px;
  --radius-lg: 20px;
  --radius-pill: 56px;
  --font-display: 'Inter', system-ui, sans-serif;
}
body { font-family: var(--font-display); background: var(--bg); color: var(--fg); }
.card { background: var(--card-bg, #fff); border: 1px solid var(--border); border-radius: var(--radius-md); }
.btn-primary { background: var(--accent); color: white; border-radius: var(--radius-pill); }
```

### 4. Design Template Gallery

For complete page layouts, check:
```bash
ls /root/open-design/design-templates/
```

Each template has a `SKILL.md` describing its purpose and usage, plus an `example.html` that shows the rendered output.

## Design System Anatomy

Each system in `design-systems/` follows a consistent structure:

```
design-systems/<name>/
  DESIGN.md        # Design rationale, visual theme, component rules
  USAGE.md         # When to use this system
  tokens.css       # CSS custom properties (COPY these into your artifact)
  tailwind-v4.css  # Tailwind v4 @theme configuration
  components.html  # Reference component gallery
  design-tokens.json # Machine-readable tokens
  manifest.json    # Metadata (name, category, version)
  preview/         # Screenshots of the system applied
  source/          # Source design files (Figma, Sketch)
```

## Example Workflow

```python
1. # Choose system
   design = "coinbase"  # Fintech project needs trust-focused design

2. # Read tokens
   import pathlib
   tokens = pathlib.Path(f"/root/open-design/design-systems/{design}/tokens.css").read_text()
   # Extract :root { ... } block and paste into artifact

3. # Read design rules for component guidance
   design_md = pathlib.Path(f"/root/open-design/design-systems/{design}/DESIGN.md").read_text()
   # Extract: button styles, card treatments, typography hierarchy

4. # Build artifact
   html = f"""<!DOCTYPE html>
   <style>{tokens}
     /* Your custom styles using var(--name) */
   </style>
   ...
   """
```

## Known Systems (Partial List)

airbnb, apple, bento, binance, bmw, bmw-m, cafe, cal, canva, cisco, claude, clay, clickhouse, cohere, coinbase, colorful, ... (150+ total)

Run `ls /root/open-design/design-systems/ | wc -l` for the current count.
