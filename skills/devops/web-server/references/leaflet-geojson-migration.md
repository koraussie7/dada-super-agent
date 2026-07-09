# Leaflet + GeoJSON Map Migration

Migrating from TerriaMap (Cesium 3D) to Leaflet (OpenStreetMap 2D) for serving point-of-interest maps with GeoJSON data from an API backend.

## Why Migrate

| Aspect | TerriaMap / Cesium | Leaflet / OSM |
|--------|-------------------|---------------|
| **API Key** | Requires Cesium Ion access token | None needed |
| **Setup** | Docker container (complex) | Single HTML file |
| **Memory** | ~200MB+ container | ~50KB JS library (CDN) |
| **Data** | JSON init file via `initializationUrls` | Standard GeoJSON via fetch API |
| **3D** | Yes (but requires token) | No (2D only) |

## Architecture

```
Browser
  │
  ├─ https://domain.com/          → Next.js / React SPA (port 3001)
  │    └─ iframe src="/map/"      → Leaflet HTML (static file)
  │
  ├─ https://domain.com/map/      → Caddy file_server
  │    └─ /var/www/map/map.html   → Leaflet + OSM + GeoJSON
  │
  └─ https://domain.com/api/geojson → Next.js API (port 3001)
       └─ ?category=food/cafe/etc
```

## Caddy Configuration

```caddy
reviewdanang.privseai.com {
    tls admin@privseai.com
    encode gzip zstd

    # /map/* → static Leaflet map
    handle_path /map/* {
        root * /var/www/map
        try_files {path} /map.html
        file_server
    }

    # Default: proxy to Next.js backend
    reverse_proxy localhost:3001
}
```

## GeoJSON API Contract

The backend should return GeoJSON FeatureCollection:

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": {
        "type": "Point",
        "coordinates": [108.2222, 16.0692]
      },
      "properties": {
        "name": "한시장",
        "address": "Da Nang, Vietnam",
        "category": "tourist"
      }
    }
  ]
}
```

## Example: CircleMarker with Category Colors

```javascript
const CATEGORIES = {
  food:     { color: '#ef4444', label: '맛집', icon: '🍜' },
  cafe:     { color: '#8b5cf6', label: '카페', icon: '☕' },
  tourist:  { color: '#3b82f6', label: '관광지', icon: '🏖️' },
  spa:      { color: '#06b6d4', label: '마사지/스파', icon: '💆' },
  hotel:    { color: '#f59e0b', label: '숙소', icon: '🏨' },
};

async function loadCategory(category) {
  const r = await fetch(`/api/geojson?category=${category}`);
  const data = await r.json();
  const info = CATEGORIES[category] || { color: '#888', label: category };

  data.features.forEach(f => {
    const [lng, lat] = f.geometry.coordinates;
    const p = f.properties || {};

    L.circleMarker([lat, lng], {
      radius: 8,
      fillColor: info.color,
      color: '#fff',
      weight: 2,
      fillOpacity: 0.9,
    }).bindPopup(`
      <b>${info.icon} ${p.name || '?'}</b><br>
      <small>${p.address || ''}</small><br>
      <span style="background:${info.color};color:#fff;padding:2px 8px;border-radius:10px;font-size:10px">
        ${info.label}
      </span>
    `).addTo(map);
  });
}

// Load all categories
['food','cafe','tourist','spa','hotel'].forEach(loadCategory);
```

## Pitfalls

- **Iframe `<base href>` + Caddy `handle_path`**: When the Leaflet page is served at `/map/` via Caddy's `handle_path /map/*` (which strips the prefix), any relative URLs in the HTML resolve against the page's URL path. This doesn't affect Leaflet tiles (they're absolute URLs), but it DOES affect fetch calls to relative API paths. Always use **absolute URLs** (e.g., `https://domain.com/api/geojson?category=...`) for GeoJSON fetches from within iframes or subdirectory-served pages.
- **Cesium Ion token**: Even if you add a token to TerriaMap, the Docker container needs to be restarted. The token must have the correct scopes (geocoding, imagery, terrain). The simplest fix is always the Leaflet replacement.
- **Cross-origin iframe access**: When the Leaflet page is served from the same domain but different path (same-origin in CORS terms), the parent page CAN access the iframe's JS objects via `iframe.contentWindow`. This enables parent-page search to interact with the map markers.
- **Marker click handling**: CircleMarker's `click` event has different coordinates than the popup's `addTo` timing. Bind popups during marker creation (not in a separate loop) to avoid timing issues.

## See Also

- `map-tile-providers.md` — Map tile provider compatibility
- `web-server` SKILL.md — "Replacing Cesium/TerriaMap with Leaflet" section
