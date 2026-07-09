# Korean-Inspired CSS Palettes

Reference palettes for Korean-branded web stores, derived from real sessions.

## 다다스토어 (Apple Light / Korean Red)

```css
:root {
  --palette-1: #e63946;       /* Korean red accent */
  --palette-2: #c1121f;       /* Darker red hover */
  --palette-3: #457b9d;       /* Steel blue secondary */
  --palette-4: #1d3557;       /* Dark navy */
  --palette-5: #f1faee;       /* Mint tint */
  --palette-6: #f8f9fa;       /* Near-white */
  --palette-7: #ffffff;
  --palette-8: #ffffff;

  --bg-primary: #ffffff;
  --bg-secondary: #f5f5f7;
  --bg-card: #ffffff;
  --bg-elevated: #fafafa;
  --text-primary: #1d1d1f;
  --text-secondary: #6e6e73;
  --text-muted: #86868b;
  --border-subtle: #e8e8ed;
  --border-medium: #d2d2d7;

  --shadow-card: 0 2px 10px rgba(0,0,0,0.04), 0 0 0 1px rgba(0,0,0,0.04);
  --shadow-elevated: 0 8px 30px rgba(0,0,0,0.08), 0 0 0 1px rgba(0,0,0,0.04);
}
```

## Miraon (Dark Replica Store)

```css
:root {
  --palette-1: #2872fa;       /* Blue accent */
  --palette-2: #1559ed;
  --palette-3: #3A4F66;
  --palette-4: #192a3d;
  --palette-5: #e1e8ed;
  --palette-6: #f2f5f7;
  --palette-7: #FAFBFC;
  --palette-8: #ffffff;

  --bg-primary: #070b16;
  --bg-secondary: #0b1020;
  --bg-card: #111827;
  --bg-elevated: #1a2332;
  --text-primary: #ffffff;
  --text-secondary: #a0aec0;
  --text-muted: #64748b;
  --border-subtle: #1e293b;
  --border-medium: #334155;

  --shadow-card: 0 1px 3px rgba(0,0,0,0.4), 0 1px 2px rgba(0,0,0,0.3);
  --shadow-elevated: 0 10px 25px -5px rgba(0,0,0,0.5), 0 4px 10px -6px rgba(0,0,0,0.4);
}
```

## Theme Conversion Notes

- Dark→Light mainly changes `--bg-*`, `--text-*`, `--border-*` variables
- Palette colors stay the same (brand identity)
- Shadow colors MUST be adjusted — dark shadows invisible on dark backgrounds, light shadows too subtle on white
