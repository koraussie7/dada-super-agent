---
name: menu-1-brand
category: design
description: |
  DADA Universe / KBIZ Hub brand identity — iOS-native glassmorphism, warm-yellow
  gradient background, frosted glass cards, 3-column icon grid, exact color tokens.
trigger: |
  When the user asks to style, theme, brand, or re-skin any page to match
  the DADA Universe / privseai.com/menu-1 look. Includes iOS home screen.
---

# Menu-1 Brand Identity

Based on `https://privseai.com/menu1/` and `https://kbizhub.com`.

## Background

Warm sunrise-to-cream yellow gradient:

```css
background: linear-gradient(180deg, #fef01b, #f9d423 40%, #ffe082 70%, #fff8e1) fixed;
```

**NEVER change this background** — it is the defining visual signature. The user explicitly rejected any other background.

## Glassmorphism

All cards, search bars, tabs, docks use frosted glass:

```css
background: rgba(255,255,255,0.55–0.8);
backdrop-filter: blur(20px);
-webkit-backdrop-filter: blur(20px);
border: 1px solid rgba(255,255,255,0.7);
border-radius: 16px;
```

## Icon Gradients (DO NOT invent)

Every icon MUST use one of these exact menu-1 gradients. **No custom colors.** Mapped by category:

| Menu-1 Class | Category | Gradient |
|-------------|----------|----------|
| `.i-dtube` | 한국식당 | `#ff0000→#cc0000→#990000` |
| `.i-peertube` | 중화요리 | `#ffcc00→#ff9500` |
| `.i-uni` | 양식/로컬식 | `#f093fb→#f5576c→#f093fb` |
| `.i-bot` | 일식당 | `#af52de→#5856d6` |
| `.i-dada` | 씨푸드 | `#00d2ff→#3a7bd5→#1e5abc` |
| `.i-live` | 케이준/해산물 | `#ff2d55→#ff3b30` |
| `.i-masto` | 마트/반찬가게 | `#6364ff→#563acc` |
| `.i-hermes` | 커피/베이커리 | `#ff6b35→#ff8c42→#ff6b35` |
| `.i-shopping` | 과일/빙수 | `#ff9500→#ff9f0a` |
| `.i-apps` | 미용실 | `#5ac8fa→#007aff` |
| `.i-dalink` | 미용/스파/마사지 | `#007aff→#0051d5` |
| `.i-puter` | 이발관 | `#8e8e93→#636366` |
| `.i-pay` | 부동산 | `#34c759→#30b350` |
| `.i-tv` | 기타편의시설 | `#48484a→#3a3a3c` |
| `.i-shorts` | 스크린골프 | `#000→#ff0050→#00f2ea` |
| (iOS purple) | 교회/성당 | `#af52de→#3751b5` |
| (iOS gold) | 주요기관 | `#ff9f0a→#e88a00` |
| (iOS light blue) | 병원/약국 | `#64d2ff→#007aff` |
| (iOS green) | 학교/학원 | `#30d158→#248a3d` |

### Gradient angle

ALL icon gradients use **145deg** (NOT 135deg). Support variable-length arrays for 2-color and 3-color gradients:

```javascript
background: linear-gradient(145deg, ' + co.join(',') + ')
```

## Typography

```css
font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", system-ui, sans-serif;
-webkit-font-smoothing: antialiased;
```

- H1: 32–34px / 700 weight / -0.5px tracking
- Clock: 64–72px / 200 weight / -2px to -3px tracking
- Body: 14–17px / 400–600 weight

## Layout

- **Max content width**: 420px
- **Icon grid**: 3–4 columns, 62×62px icons, 16px border-radius
- **Icon shadow**: `0 4px 12px rgba(0,0,0,0.3)`
- **Section cards**: frosted glass with 16px padding
- **Dock**: Fixed bottom, frosted glass pill shape, 52×52px icons
- **Clock**: Above icons, large weight-200 display

## iOS Home Screen Mode

When building a full iOS home screen mockup (iPhone frame):

1. **Frame**: 390×844px, rounded 56px, dark border (`#1c1c1e` 3px + `#3a3a3c` 6px)
2. **Dynamic Island**: 126×36px black pill at top center
3. **Status bar**: Time left, signal/wifi/battery icons right
4. **Clock**: 72px weight-200
5. **Search bar**: Glassmorphism with magnifying glass icon
6. **Widget cards**: 2-column frosted glass stats
7. **Icon grid**: 4 columns per row
8. **Dock**: 4 icons in frosted glass pill
9. **Home indicator**: 136×5px gray bar at bottom

## JavaScript Pitfalls

- **SVG in JS strings**: Always use double quotes `"` for SVG attributes when the JS string is single-quoted. NEVER use single quotes `'` inside an SVG that's in a single-quoted string — it will break JS parsing.
- **Long single-line EMOJI maps**: Keep EMOJI entries simple emoji characters, not inline SVGs. If SVG icons are needed, store them separately or use a different rendering approach.
- **Gradient rendering**: When supporting variable-length color arrays, use `co.join(',')` rather than `co[0]+','+co[1]` to handle 2-color and 3-color gradients uniformly.

## References

See `references/ios-home-screen.html` for the full iOS home screen template.
