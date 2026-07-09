# Session: 2026-05-17 — Hotel LocationSearchWidget + Google Maps API Live

## What was done

### 🏨 Hotel LocationSearchWidget 적용
- Replaced `TextEditingController _locationController` with `SelectedLocation? _destinationLocation`
- Swapped `_buildLocationField()` (plain TextField) → `LocationSearchWidget`
- Created `_HotelCard` on home screen (amber-red gradient, `Icons.hotel`)
- Registered route `/hotel/request` in main.dart

### 🔑 Google Maps API Key — Fully Verified
- Key: `AIzaSyDuvRzNI1RjGI_f-wvAmxZ0sN6kf2-3RYI`
- Places API ✅ → `curl -X POST /api/location/search -d '{"query":"Gangnam Seoul"}'` → 5 results, Status: OK
- Geocoding API ✅ → `curl -X POST /api/location/geocode -d '{"address":"Gangnam-gu, Seoul"}'` → `37.496, 127.062`
- Reverse Geocode ✅ → `curl -X POST /api/location/reverse-geocode -d '{"lat":37.5665,"lng":126.978}'` → `"110 Sejong-daero, Jung District, Seoul, South Korea"`

### 🐛 Bug fixed: Korean address ZERO_RESULTS
- Root cause: `types=address` parameter restricts Places results to street-level addresses only
- Korean district names ("Gangnam, Seoul", "Hongdae") return ZERO_RESULTS with this filter
- Fix: Removed `types` parameter entirely. Added `region=kr` + `components=country:kr`
- Before: "Gangnam Seoul" → ZERO_RESULTS
- After: "Gangnam Seoul" → 5 results including district + sub-localities

### Build & Deploy
- `flutter build web --no-tree-shake-icons` — 82.8s, successful
- Deployed to `/var/www/html/` (nginx on privseai.com)
- All 4 service cards now visible: Food Delivery 🍔 → Taxi 🚗 → Massage 💆 → Hotel 🏨

## Files modified
```
flutter_app/lib/screens/hotel_request_screen.dart   (LocationSearchWidget + imports)
flutter_app/lib/screens/home_screen.dart              (_HotelCard added)
flutter_app/lib/main.dart                              (/hotel/request route)
```

## Remaining
- Flutter: no pending changes. All 4 services have LocationSearchWidget.
- Backend: All 4 routers registered in main.py.
