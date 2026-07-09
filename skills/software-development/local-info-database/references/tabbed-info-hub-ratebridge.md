# Tabbed Info Hub: RateBridge + Coupon Codes Example

This reference documents the real-world implementation of a tabbed info hub at `privseai.com/danang/` that combines a live exchange rate SPA (RateBridge) with static coupon code content from Obsidian.

## Page Structure

```
privseai.com/danang/
├── index.html              # Hub page with 2 tabs
├── index-ratebridge-only.html  # Backup: standalone RateBridge (no tabs)
├── assets/
│   ├── index-v2.js         # Bundled RateBridge SPA (minified)
│   └── index-omoFANlj.css  # Shared theme CSS
├── images/                 # Danang photos (bridge, skyline, etc.)
├── logo.png                # Logo
└── Gemini_Generated_Image_*.png
```

## Tab Layout

| Tab | Content | Source |
|-----|---------|--------|
| 💱 환전정보 | RateBridge — live exchange calculator with ticker, converter, reference rates | FastAPI backend on port 8002, Frankfurter API + Myanmar market rates |
| 🏷️ 할인코드 | Da Nang coupon codes from 10 platforms (Peaktime, Klook, Agoda, etc.) | Obsidian vault: `danang_coupon_codes_korean.md` |

## RateBridge SPA Architecture

### Backend (FastAPI)

```
/root/ratebridge-danang/backend/
├── app/
│   ├── main.py             # FastAPI entry point (port 8002)
│   ├── core/config.py      # Settings: API keys, CORS origins, cache TTL
│   ├── routers/
│   │   ├── rates.py        # GET /api/rates, GET /api/currencies
│   │   └── convert.py      # GET /api/convert?from=X&to=Y&amount=Z
│   ├── schemas/             # Pydantic models
│   └── services/
│       ├── rate_service.py          # Core: SUPPORTED_CURRENCIES, fallback rates, fetch logic
│       ├── myanmar_market_service.py # Myanmar Market API for MMK rates
│       ├── binance_service.py        # Fallback MMK from Binance P2P
│       ├── cbm_service.py            # CBM (Central Bank of Myanmar) official rate
│       ├── airwallex_service.py      # Airwallex API integration
│       └── cache_service.py          # In-memory TTL cache
```

### Supported Currencies (11)

USD (base) → **VND** → KRW → THB → MMK → EUR → PHP → MYR → RUB → LAK → KHR

VND is placed second (after USD) to prioritize the local currency.

### Rate Resolution Strategy

1. Try **Frankfurter API** (free, EUR-based, converted to USD base)
2. For MMK: try **Myanmar Market API** → **Binance P2P** → **CBM official** (best available)
3. Fallback rates for currencies Frankfurter doesn't cover:
   - VND: 25,400
   - MMK: 2,100
   - RUB: 80
   - LAK: 20,000
   - KHR: 4,000

### Frontend (Vanilla JS SPA)

```
/root/ratebridge-danang/frontend/
├── index.html              # Source template (copied to deployed)
├── vite.config.js          # Vite build config (base: '/danang/')
├── assets/
│   ├── scripts/
│   │   ├── app.js          # Main SPA logic (420 lines)
│   │   └── i18n.js         # KO/EN internationalization
│   └── styles/
│       ├── tokens.css      # Design tokens (dark/light theme)
│       └── app.css         # Layout & component CSS (570 lines)
├── dist/                   # Vite build output
└── public/                 # Static assets
```

The deployed `index-v2.js` is a manually-modified version of the Vite build output (to add customizations without rebuilding the entire toolchain).

### Key SPA Features

- **Converter:** Bidirectional (swap button), 11 currencies, real-time calculation
- **Ticker:** 10 USD-based pairs in horizontal scroll rail
- **Reference Rates:** 12 curated cross-currency pairs
- **Copy-to-Clipboard:** Formatted quote with rate applied
- **Quote Log:** Session history of copied quotes
- **Dark/Light Theme:** Persisted in localStorage
- **KO/EN Language Switch:** Full i18n for all UI strings
- **Status Indicator:** Live/offline connection status

### Caddy Configuration

```caddy
privseai.com {
    tls /etc/letsencrypt/live/privseai.com/...pem

    # API reverse proxy
    @danang_api path /danang/api/*
    handle @danang_api {
        uri strip_prefix /danang
        reverse_proxy localhost:8002
    }

    # Static file serving
    redir /danang /danang/ 308
    handle_path /danang/* {
        root * /var/www/privseai/danang
        file_server
    }
}
```

**Critical:** The `handle_path` block must come BEFORE any catch-all `handle` block (like the Flutter SPA catch-all) to avoid path collisions.

## How VND Was Added End-to-End

### Step 1: Backend
File: `rate_service.py`
```python
SUPPORTED_CURRENCIES = ["USD", "VND", "MMK", "THB", "EUR", "KRW", "RUB", "LAK", "PHP", "KHR", "MYR"]
FALLBACK_RATES["VND"] = 25400.0
```

### Step 2: Frontend i18n
File: `i18n.js`
```javascript
ccyVND: "베트남 동",  // KO
ccyVND: "Vietnamese Dong",  // EN
```

### Step 3: Frontend app.js — ALL_CCYS
```javascript
const ALL_CCYS = ['USD', 'VND', 'KRW', 'THB', 'MMK', 'EUR', 'PHP', 'MYR', 'RUB', 'LAK', 'KHR'];
```

### Step 4: Ticker — add first in array
```javascript
{ id: 'tick-usd-vnd', from: 'USD', to: 'VND' },
```

### Step 5: Tick decimals — VND uses 0 like MMK/LAK/KHR
```javascript
o.to==="KRW"?2:o.to==="MMK"||o.to==="LAK"||o.to==="KHR"||o.to==="VND"?0:4
```

(Same pattern applied to 4 locations: ticker decimals, ref rate decimals, converter result decimals, secondary result decimals.)

### Step 6: Currency picker buttons (HTML)
```html
<button type="button" class="ccy-btn" data-from="VND">VND</button>
```
Added after KRW in both `from-picker` and `to-picker`.

### Step 7: Deployed JS — same changes in minified `index-v2.js`
The minified bundle was manually patched with the same VND additions using `execute_code` (Python string replacement), since rebuilding the Vite project may produce a different hash name.

## Key Observations

- **Minified JS patching:** The deployed `index-v2.js` is a standalone minified bundle that combines i18n + app logic. Changes to the source files (app.js, i18n.js) don't auto-deploy; both the source AND the deployed `index-v2.js` must be patched separately.
- **Tab page wraps, doesn't replace:** The hub page keeps the SPA's full HTML/JS/CSS intact. The tab structure is ADDED around it — the SPA script still runs and works exactly as before.
- **Backup first:** Before restructuring the page, backup the working standalone SPA (`cp index.html index-ratebridge-only.html`).
- **Element IDs must match:** The SPA script caches DOM elements by ID on load. Every ID the SPA expects (`from-picker`, `amount`, `result-main`, `copy-btn`, `ref-rates-grid`, etc.) must exist in the DOM when the SPA script runs, even if the tab is not initially visible.
