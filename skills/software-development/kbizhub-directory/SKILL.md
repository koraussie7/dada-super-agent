---
name: kbizhub-directory
description: "KBIZ Hub (kbizhub.com) — iOS-style Korean business directory for Da Nang. HTML/CSS/JS single-page app with 19 categories, 226+ listings, modal detail view, search, category tabs, DADA dock."
---

# KBIZ Hub Business Directory

## Architecture
- **Single HTML file**: `/var/www/kbizhub/index.html`
- **Data**: `/var/www/kbizhub/data.json` (JSON array of business objects)
- **CSS**: iOS-style inline styles + loads `/menu/_shared/menu.css` for DADA gradient background
- **JS**: Vanilla ES5 (no build step) — fetch data.json, group by category, render grid

## Data Format
```json
[{"name":"업소명","phone":"전화번호","kakao":"카톡링크","category":"카테고리","hours":"영업시간"}]
```

## Icon System
```javascript
// EMOJI map — supports both emoji strings and SVG HTML strings
var EMOJI = {
  '카테고리명':'🍜',                    // emoji
  '카테고리명':'<svg>...</svg>'          // SVG (must start with '<svg')
};

// COLORS map — supports both 2-color and 3-color gradients
var COLORS = {
  '카테고리명':['#color1','#color2'],          // 2-color
  '카테고리명':['#color1','#color2','#color3'] // 3-color
};
```

## Critical Rules

### MUST match menu-1 (DADA Universe) design exactly
- Background: `linear-gradient(180deg, #fef01b, #f9d423 40%, #ffe082 70%, #fff8e1) fixed`
- Text color: `#3e2723` (dark brown)
- Icon size: `62×62px`, `border-radius: 16px`
- Gradient angle: **145deg** (NOT 135deg)
- Box shadow: `0 4px 12px rgba(0,0,0,0.4)`
- Font: `-apple-system, BlinkMacSystemFont, ...`

### Colors must be menu-1 exact gradients
The 15 menu-1 icon gradients map to categories:
```
i-dtube:    #ff0000→#cc0000→#990000     (red, 3-color)
i-peertube: #ffcc00→#ff9500             (gold, 2-color)
i-uni:      #f093fb→#f5576c→#f093fb    (pink, 3-color)
i-bot:      #af52de→#5856d6             (purple, 2-color)
i-dada:     #00d2ff→#3a7bd5→#1e5abc    (cyan, 3-color)
i-live:     #ff2d55→#ff3b30             (red, 2-color)
i-masto:    #6364ff→#563acc             (blue, 2-color)
i-hermes:   #ff6b35→#ff8c42→#ff6b35    (orange, 3-color)
i-shopping: #ff9500→#ff9f0a             (orange, 2-color)
i-apps:     #5ac8fa→#007aff             (light blue, 2-color)
i-dalink:   #007aff→#0051d5             (blue, 2-color)
i-puter:    #8e8e93→#636366             (gray, 2-color)
i-pay:      #34c759→#30b350             (green, 2-color)
i-tv:       #48484a→#3a3a3c             (dark gray, 2-color)
i-shorts:   #000→#ff0050→#00f2ea        (multi, 3-color)
```

### Rendering (gradient must support variable-length arrays)
```javascript
// Render icon background — co.join(',') supports 2 or 3 colors
h += '<div class="biz-icon" style="background:linear-gradient(145deg,' + co.join(',') + ')">' + icon + '</div>';
```

### User Preferences
- NO emoji icons for categories (emoji = "촌스럽다") — use SVG icons
- NO pastel colors when user says "세련돼게" — use deep/vivid iOS system colors
- User may change direction mid-iteration (pastel → vivid is common)
- Always match menu-1 reference exactly when asked
- Never use own design ideas — user says "너의 디자인을 쓰지마"

## Dock Bar (bottom)
4 app icons with menu-1 exact gradients:
- M (Mastodon/privseai): #6364ff→#563acc
- U (Universe): #f093fb→#f5576c→#f093fb (3-color!)
- P (Puter): #8e8e93→#636366
- $ (USDT): #ff9500→#ff9f0a

## Common Edits

### Change icon colors
Edit the `COLORS` object. Each array becomes the gradient stops.

### Add SVG icon
Replace emoji string with `<svg>...</svg>` in `EMOJI` object. Update render logic:
```javascript
var isSvg = e.startsWith('<svg');
// In section-title:
(isSvg ? '<span style="display:inline-block;vertical-align:middle;width:26px;height:26px">' + e + '</span>' : e)
// In biz-icon:
(isSvg ? e : '<span>' + e + '</span>')
```

### Add new category
1. Add business entries with new `category` value in `data.json`
2. Add emoji/SVG to `EMOJI` map
3. Add color array to `COLORS` map

## Files
- `/var/www/kbizhub/index.html`
- `/var/www/kbizhub/data.json`
