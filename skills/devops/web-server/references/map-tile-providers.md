# Map Tile Providers for Flutter Web

Reference for which tile providers work (and don't) when using `flutter_map` in Flutter Web.

## Test Results (from session, May 2026)

| Provider | URL Pattern | Status | Notes |
|----------|------------|--------|-------|
| **CartoDB dark** | `https://a.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png` | ✅ HTTP 200 | Free, no API key, dark theme |
| **OpenStreetMap** | `https://tile.openstreetmap.org/{z}/{x}/{y}.png` | ✅ HTTP 200 | Free, no key, light theme only |
| **Stadia dark** | `https://tiles.stadiamaps.com/tiles/alidade_smooth_dark/{z}/{x}/{y}{r}.png` | ❌ HTTP 401 | Requires API key |
| **Jawg Maps** | `https://tile.jawg.io/jawg-dark/{z}/{x}/{y}{r}.png?access-token=...` | ❌ HTTP 403 | Token expired/blocked |

## Recommended Default

For dark-themed Flutter apps with flutter_map:

```dart
TileLayer(
  urlTemplate:
      'https://a.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
  userAgentPackageName: 'com.your.app',
),
```

## CSP Requirements

When using CartoDB tiles, the Caddyfile CSP must include:

```
connect-src 'self' ... https://*.cartocdn.com https://*.carto.com
```

CartoDB tiles load via `img-src` normally, but Flutter Web may use `connect-src` for tile fetching depending on the version. Add both to be safe:

```
img-src 'self' data: https:;
connect-src 'self' ... https://*.cartocdn.com https://*.carto.com;
```

## Troubleshooting

If tiles fail to render:
1. **Browser console**: Check for CSP violations or 403/404 errors on tile URLs
2. **Direct test**: `curl -s -o /dev/null -w "HTTP %{http_code}\n" "https://a.basemaps.cartocdn.com/dark_all/14/8805/5400.png"`
3. **CSP check**: Ensure the tile domain is in both `img-src` and `connect-src`
4. **Hard refresh**: Ctrl+Shift+R to bypass browser cache
5. **Incognito mode**: Test in private window to rule out cached service worker
