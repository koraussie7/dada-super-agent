# Web App Proxy & Rendering Debugging

Reverse proxy misconfiguration often manifests as blank pages, infinite loading, or API call failures — especially when iframes, path stripping, or 3D globe libraries are involved.

## 1. TLS Certificate Issues

### `tls internal` → Browser Blocked

Caddy's `tls internal` generates self-signed certs. Browsers reject them with `ERR_CERT_AUTHORITY_INVALID`.

**Fix:** Switch to Let's Encrypt:
```
tls internal              # ❌ self-signed
tls admin@example.com     # ✅ Let's Encrypt auto
```

**Verify:**
```bash
curl -sI https://domain.com 2>/dev/null | head -5
dig +short domain.com       # Must point to this server
```

**Note:** Port 80 must be reachable for Let's Encrypt HTTP-01 challenge. Flush iptables NAT if k3s blocked it:
```bash
iptables -t nat -F && ip6tables -t nat -F
```

---

## 2. Caddy `handle_path` vs `handle` — Path Stripping

### `handle_path` strips the matched prefix before proxying
```
handle_path /map/* { reverse_proxy localhost:3003 }
```
Request: `/map/api/geojson` → upstream gets: `/api/geojson` ✅

### `handle` preserves the full path
```
handle /api/* { reverse_proxy localhost:3001 }
```
Request: `/api/geojson` → upstream gets: `/api/geojson` ✅

### Common Pitfall: Iframe Base URL + handle_path

An iframe with `<base href="/map/">` causes relative URLs to resolve AGAINST `/map/`.

If init file uses `/api/geojson` (relative path):
- iframe → browser resolves to `/map/api/geojson`
- `handle_path /map/*` strips `/map` → upstream gets `/api/geojson`
- Goes to TerriaMap (port 3003), NOT Next.js (port 3001)

**Fix options:**

| Option | Method |
|--------|--------|
| **Absolute URLs** | `"url": "https://domain.com/api/geojson?category=food"` |
| **Specific handler** | `handle_path /map/api/* { reverse_proxy localhost:3001 }` before general `/map/*` |

---

## 3. 3D Globe (Cesium/TerriaMap) Infinite Loading

### Symptom
- "Loading the map, please wait..." indefinitely
- No JS errors in console
- Map UI controls render but globe/tiles never appear

### Root Cause: Missing Cesium Ion Access Token

CesiumJS v1.104+ **requires** a valid Ion token for globe rendering.
```json
{ "cesiumIonAccessToken": "" }  // ❌ never loads
```

### Fix Options

| Option | Dependencies | Result |
|--------|-------------|--------|
| **Switch to Leaflet 2D** | None (CDN) | ✅ Working map immediately |
| **Provide Cesium token** | Cesium Ion account | Full 3D globe |

### Leaflet Fallback (recommended)
```html
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<div id="map"></div>
<script>
const map = L.map('map', { center: [lat, lng], zoom: 16 });
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png').addTo(map);
L.circleMarker([lat, lng], { radius: 8, fillColor: '#ef4444', color: '#fff', weight: 2, fillOpacity: 0.9 })
  .bindPopup(`<b>${name}</b>`).addTo(map);
</script>
```

### Caddy Config (static file)
```caddy
handle_path /map/* {
    root * /path/to/static
    try_files {path} /map.html
    file_server
}
```

---

## 4. Quick Diagnostic Checklist

- [ ] TLS: `tls internal` or Let's Encrypt? → `curl -sI https://domain.com`
- [ ] DNS resolves? → `dig +short domain.com`
- [ ] Port 80 reachable? → `curl -sI http://domain.com`
- [ ] Caddy `handle_path` stripping correct prefix?
- [ ] Iframe `<base href>`: API URLs resolve correctly?
- [ ] Absolute vs relative URLs in iframe content?
- [ ] 3D map: Cesium Ion token configured?
- [ ] Fallback possible? (Leaflet 2D)
- [ ] Caddy vhost imported in main Caddyfile? → `grep "import" /etc/caddy/Caddyfile`
- [ ] Backend services running? → `systemctl status` or `ps aux | grep`
