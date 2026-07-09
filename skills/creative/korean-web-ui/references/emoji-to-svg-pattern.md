# Emoji → SVG Icon Replacement Pattern

When the user says an icon is "촌스럽다" (tacky), replace emoji with inline SVG.

## Pattern

In the EMOJI map object, store an SVG string instead of an emoji character:

```javascript
// BEFORE (tacky):
'마트/반찬가게':'🛒',

// AFTER (sophisticated):
'마트/반찬가게':'<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a2 2 0 0 1-2 2H5l-1-9h16l-.5 4"/><path d="M7 16a2 2 0 1 0 0 4 2 2 0 0 0 0-4z"/><path d="M17 16a2 2 0 1 0 0 4 2 2 0 0 0 0-4z"/></svg>',
```

## Detection Logic

Check if value is SVG vs emoji using `startsWith('<svg')`:

```javascript
var e = EMOJI[c] || '📍';
var isSvg = e.startsWith('<svg');
```

## Rendering

### In section titles (inline):
```javascript
h += '<div class="section-title">' +
  (isSvg
    ? '<span style="display:inline-block;vertical-align:middle;width:26px;height:26px">' + e + '</span>'
    : e) +
  ' ' + c + '</div>';
```

### In grid icons (inside round gradient container):
```javascript
h += '<div class="biz-icon" style="background:linear-gradient(145deg,'+co.join(',')+')">' +
  (isSvg ? e : '<span>'+e+'</span>') +
  '</div>';
```

Note: gradient rendering uses `co.join(',')` to support both 2-color and 3-color gradients. Angle is 145deg (matching menu-1).

## SVG Design Rules
- `stroke="#fff"` — white stroke on gradient backgrounds
- `fill="none"` — outline style
- `stroke-width="2"` — bold enough to be visible at 28px
- `stroke-linecap="round"` + `stroke-linejoin="round"` — friendly iOS feel
- Keep paths simple (3-5 path elements max)
- Source: Feather Icons / Lucide / Heroicons style

## Icons to Replace

| Category | Current Emoji | Better SVG |
|----------|--------------|------------|
| 마트/반찬가게 | 🛒 | Shopping cart (3 paths) |
| 부동산 | 🏠 | Home (2 paths) |
| 기타편의시설 | 📋 | Clipboard (2 paths) |
| 교회/성당 | ⛪ | Church (3 paths) |
| 주요기관 | 🏛️ | Building (3 paths) |
| 병원/약국 | 🏥 | Cross (2 paths) |
| 학교/학원 | 📚 | Book (2 paths) |
| 미용실 | 💇 | Scissors (2 paths) |
| 이발관 | ✂️ | Scissors (2 paths) |
| 스크린골프 | 🏌️ | Golf (3 paths) |

## Color Maps

**⚠️ CURRENT (Jun 2026): menu-1 Exact Match**

After the user said "Menu-1 과 아이콘색을 일치" (match icon colors with menu-1), the colors are now menu-1's original gradient colors. The `COLORS` map entries can have 2 or 3 colors. Rendering uses `co.join(',')` and `linear-gradient(145deg, ...)`.

```javascript
var COLORS = {
  '한국식당':['#ff0000','#cc0000','#990000'],'중화요리':['#ffcc00','#ff9500'],
  '양식/로컬식':['#f093fb','#f5576c','#f093fb'],'일식당':['#af52de','#5856d6'],
  '씨푸드':['#00d2ff','#3a7bd5','#1e5abc'],'케이준/해산물':['#ff2d55','#ff3b30'],
  '마트/반찬가게':['#6364ff','#563acc'],'커피/베이커리':['#ff6b35','#ff8c42','#ff6b35'],
  '과일/빙수':['#ff9500','#ff9f0a'],'미용실':['#5ac8fa','#007aff'],
  '미용/스파/마사지':['#007aff','#0051d5'],'이발관':['#8e8e93','#636366'],
  '부동산':['#34c759','#30b350'],'기타편의시설':['#48484a','#3a3a3c'],
  '스크린골프':['#000','#ff0050','#00f2ea'],'교회/성당':['#af52de','#3751b5'],
  '주요기관':['#ff9f0a','#e88a00'],'병원/약국':['#64d2ff','#007aff'],
  '학교/학원':['#30d158','#248a3d']
};
var DEF = ['#667eea','#764ba2'];
```

Colors map to menu-1 icon classes:

| Category | menu-1 Class | Source Colors |
|----------|-------------|---------------|
| 한국식당 | `.i-dtube` | #ff0000→#cc0000→#990000 |
| 중화요리 | `.i-peertube` | #ffcc00→#ff9500 |
| 양식/로컬식 | `.i-uni` | #f093fb→#f5576c→#f093fb |
| 일식당 | `.i-bot` | #af52de→#5856d6 |
| 씨푸드 | `.i-dada` | #00d2ff→#3a7bd5→#1e5abc |
| 케이준/해산물 | `.i-live` | #ff2d55→#ff3b30 |
| 마트/반찬가게 | `.i-masto` | #6364ff→#563acc |
| 커피/베이커리 | `.i-hermes` | #ff6b35→#ff8c42→#ff6b35 |
| 과일/빙수 | `.i-shopping` | #ff9500→#ff9f0a |
| 미용실 | `.i-apps` | #5ac8fa→#007aff |
| 미용/스파/마사지 | `.i-dalink` | #007aff→#0051d5 |
| 이발관 | `.i-puter` | #8e8e93→#636366 |
| 부동산 | `.i-pay` | #34c759→#30b350 |
| 기타편의시설 | `.i-tv` | #48484a→#3a3a3c |
| 스크린골프 | `.i-shorts` | #000→#ff0050→#00f2ea |
| 교회/성당 | (iOS purple) | #af52de→#3751b5 |
| 주요기관 | (iOS gold) | #ff9f0a→#e88a00 |
| 병원/약국 | (iOS light blue) | #64d2ff→#007aff |
| 학교/학원 | (iOS green) | #30d158→#248a3d |

**Gradient rendering (supports 2 or 3 colors):**
```javascript
// In the HTML string:
'background:linear-gradient(145deg,'+co.join(',')+')'
```
This gives `linear-gradient(145deg,#ff0000,#cc0000,#990000)` for 3-color or `linear-gradient(145deg,#6364ff,#563acc)` for 2-color.

**IMPORTANT:** The user rejected the intermediate "Rich/Saturated" palette. The FINAL palette is menu-1 exact colors above. Do NOT use the palettes below unless explicitly requested.

### Superseded: Rich/Saturated Color Map (Jewel Tones)

Previously applied when user said "색상진하고 세련돼게". Rejected in favor of menu-1 exact match. Keep for reference only.

```javascript
var COLORS = {
  '한국식당':['#E53935','#B71C1C'],'중화요리':['#F57C00','#E65100'],
  '양식/로컬식':['#7B1FA2','#4A148C'],'일식당':['#D81B60','#880E4F'],
  '씨푸드':['#00897B','#004D40'],'케이준/해산물':['#F4511E','#BF360C'],
  '마트/반찬가게':['#1E88E5','#0D47A1'],'커피/베이커리':['#6D4C41','#3E2723'],
  '과일/빙수':['#E91E63','#AD1457'],'미용실':['#AD1457','#6A1B9A'],
  '미용/스파/마사지':['#3949AB','#1A237E'],'이발관':['#546E7A','#263238'],
  '부동산':['#4E342E','#3E2723'],'기타편의시설':['#78909C','#455A64'],
  '스크린골프':['#2E7D32','#1B5E20'],'교회/성당':['#5C6BC0','#283593'],
  '주요기관':['#F9A825','#F57F17'],'병원/약국':['#42A5F5','#1565C0'],
  '학교/학원':['#26A69A','#00695C']
};
var DEF = ['#667eea','#764ba2'];
```

### Superseded: Pastel Color Map

Previously requested when user said "파스텔톤으로 색상도 다양하게". Keep for reference only.

```javascript
var COLORS = {
  '한국식당':['#FFAB91','#FF8A65'],'중화요리':['#FFE082','#FFD54F'],
  '양식/로컬식':['#CE93D8','#BA68C8'],'일식당':['#F8BBD0','#F48FB1'],
  '씨푸드':['#80CBC4','#4DB6AC'],'케이준/해산물':['#FFE0B2','#FFCC80'],
  '마트/반찬가게':['#90CAF9','#64B5F6'],'커피/베이커리':['#FFCC80','#FFB74D'],
  '과일/빙수':['#FF8A80','#FF5252'],'미용실':['#F48FB1','#EC407A'],
  '미용/스파/마사지':['#B39DDB','#9575CD'],'이발관':['#B0BEC5','#90A4AE'],
  '부동산':['#A5D6A7','#81C784'],'기타편의시설':['#E0E0E0','#BDBDBD'],
  '스크린골프':['#80DEEA','#4DD0E1'],'교회/성당':['#9FA8DA','#7986CB'],
  '주요기관':['#FFD54F','#FFC107'],'병원/약국':['#B3E5FC','#81D4FA'],
  '학교/학원':['#B2DFDB','#80CBC4']
};
var DEF = ['#667eea','#764ba2'];
```
