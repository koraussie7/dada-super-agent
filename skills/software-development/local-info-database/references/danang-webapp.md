# Da Nang Self-Contained HTML Web App

This reference documents the single-file HTML web app deployed at `https://privseai.com/danang/`.

## Deployment Structure

```
/var/www/privseai/danang/
└── index.html          # ~28KB single-file web app
```

## Architecture

### Data Flow

```
/root/danang-db/danang_info.db (SQLite)
    │
    ▼
export via Python → JSON structure
    │
    ▼
injected into <script>DATA = {...}</script> in index.html
    │
    ▼
JavaScript client-side search & render
```

### Search Logic

```javascript
function doSearch() {
  const q = document.getElementById('searchInput').value.trim().toLowerCase();
  // Filter by: currentFilter (category) + query string
  // Query matches against: name_ko, name_vi, name_en, tags, description_ko, address, district
  // Results sorted by: rating DESC (from DB)
  // Emergency contacts shown by default unless filtered to non-emergency category
}
```

### UI Components

| # | Component | Implementation |
|---|-----------|----------------|
| 1 | **Splash screen** | CSS animated logo + loader, fades out after 600ms |
| 2 | **Sticky search bar** | Fixed top with orange accent on focus |
| 3 | **Category filter pills** | Horizontal scrollable, active state with `.active` class |
| 4 | **Stats bar** | "N개 장소 · M개 비상연락처" + update date |
| 5 | **Card list** | Each place = card with: emoji+name+badge, rating stars, meta row (address/hours/price), description, tags, action buttons |
| 6 | **Emergency grid** | CSS grid of cards with red accent, large phone numbers, one-tap call |
| 7 | **Toast notification** | Bottom-center slide-in for copy confirmation |

### Card Rendering

```javascript
function renderCard(place) {
  return `
  <div class="card">
    <div class="card-top">
      <div class="card-title">${emoji} ${esc(name_ko)} <span class="badge ${badgeClass}">${catName}</span></div>
      ${rating ? `<div class="card-rating"><span class="star">${stars}</span> ${rating}</div>` : ''}
    </div>
    <div class="card-meta">
      ${address ? `<span>📍 ${address}</span>` : ''}
      ${hours ? `<span>🕐 ${hours}</span>` : ''}
      ${price ? `<span class="price">💰 ${price}</span>` : ''}
    </div>
    ${description ? `<div class="card-desc">${description}</div>` : ''}
    ${tags ? `<div class="card-tags">${tags.map(t => '<span class="tag">#'+t+'</span>').join('')}</div>` : ''}
    <div class="card-actions">
      <button class="copy-btn" onclick="copyCard(this, ${id})">📋 복사</button>
      ${phone ? `<a class="call-btn" href="tel:${digits}">📞 전화</a>` : ''}
    </div>
  </div>`;
}
```

### Copy Format (KakaoTalk optimized)

```
🌴 미꽝 (Mì Quảng)
📌 🍜 맛집
📍 20 Nguyễn Chí Thanh, Hải Châu
🕐 06:00-22:00
📞 +84-236-389-1234
💰 $
⭐ 4.5

다낭 대표 미꽝. 현지인 인정 가성비

#현지인맛집 #미쿠엉 #쌀국수
💡 점심시간(11:30-13:00) 줄 길 수 있음
```

### Caddy Configuration

```caddy
# Added to privseai.com block BEFORE the catch-all handle:
handle_path /danang/* {
    root * /var/www/privseai/danang
    file_server
}
```

### Key CSS Decisions

| Decision | Rationale |
|----------|-----------|
| Dark theme (`#0f1322` background) | Easier on eyes for mobile night use, modern feel |
| `maximum-scale=1.0` | Prevents iOS zoom when tapping input field |
| Noto Sans KR font | Best Korean font rendering, Google Fonts CDN |
| `#ff8c42` orange accent | Warm color associated with travel/tourism |
| Card `:active { scale(.98) }` | Native-feeling touch feedback |
| Emergency cards red-tinted | Urgency signaling, instantly recognizable |
| No external dependencies | Single file works offline after first load (CDN font cached) |

### Performance

- **File size:** ~28KB (gzip ~8KB over wire)
- **Render time:** <100ms after JS parse (client-side only, no network)
- **Data size:** ~12KB JSON for 19 places + 8 emergencies
- **Fully self-contained:** No API calls, no database connections at runtime
