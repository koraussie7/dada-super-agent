# Google Maps → Nominatim (Free OSM) Migration

## Why
- Google Maps Geocoding API: **유료** (pay-as-you-go, no free tier for production)
- Nominatim (OpenStreetMap): **완전 무료**, no API key required
- Rate limit: 1 req/s (generous for small apps)

## Changed Files

### `app/routers/location.py`
- All 3 endpoints rewritten: `/api/location/search`, `/api/location/geocode`, `/api/location/reverse-geocode`
- Google Maps URLs → `https://nominatim.openstreetmap.org/search` and `.../reverse`
- Removed `GOOGLE_MAPS_API_KEY` dependency from the code (key can stay in `.env`, won't be read)
- Added rate limiter (`asyncio.sleep(1.0 - since_last)`)
- Health check now returns `{"provider": "Nominatim (OpenStreetMap)", "cost": "FREE", ...}`

### `app/routers/hotel_booking.py`
- New: auto-geocode `location` → `lat`/`lng` via `_geocode_location()` helper
- New: `HotelBidIn` accepts `lat`/`lng` for hotel position
- New: Haversine distance formula (`haversine_km()`)
- New: `GET /hotel/bids/{id}?max_distance_km=N` — radius filter
- New: `GET /hotel/nearby?lat=...&lng=...&radius_km=N` — nearby discovery
- Enhanced: `GET /hotel/bids/{id}?sort_by=distance|price|rating`

## Nominatim API Reference

### Geocode (address → lat/lng)
```
GET https://nominatim.openstreetmap.org/search
  ?q=Seoul+Gangnam
  &format=json
  &limit=1
Headers: User-Agent: DADA-AI/1.0
```
Returns: `[{"lat": "37.5177", "lon": "127.0473", "display_name": "...", ...}]`

### Reverse Geocode (lat/lng → address)
```
GET https://nominatim.openstreetmap.org/reverse
  ?lat=37.5177&lon=127.0473
  &format=json
Headers: User-Agent: DADA-AI/1.0
```
Returns: `{"display_name": "...", "address": {"city": "...", ...}}`

### Search (autocomplete / places)
Same as Geocode endpoint, use `limit=5` for suggestions.

## Rules
1. **Always set User-Agent header** — Nominatim blocks requests without it
2. **Max 1 request per second** — the code uses `asyncio.sleep()` to enforce this
3. **No API key needed** — but be a good citizen: cache results if making many calls
4. **Korean addresses work well** — tested with "서울 강남구 역삼동" → 37.49988, 127.03856

## Haversine Formula (Python stdlib)

```python
import math

def haversine_km(lat1, lng1, lat2, lng2):
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * \
        math.cos(math.radians(lat2)) * math.sin(dlng / 2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
```

## Rollback (if needed)
To revert to Google Maps:
1. Restore old `location.py` (set `GOOGLE_MAPS_API_KEY` back)
2. Remove `lat`/`lng` from `hotel_booking.py` (optional, reverts to text-only)
3. Restart uvicorn
