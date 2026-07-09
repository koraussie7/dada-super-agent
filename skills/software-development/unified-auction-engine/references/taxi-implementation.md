# Taxi Implementation (2026-05-17)

## Files Created/Modified

### New Files
| File | Lines | Purpose |
|------|-------|---------|
| `server/app/routers/taxi_booking.py` | 130+ | 4 endpoints: POST /taxi/request, POST /taxi/bid/{id}, GET /taxi/bids/{id}, POST /taxi/select/{id} |
| `flutter_app/lib/services/taxi_service.dart` | 280+ | ChangeNotifier: ride lifecycle, polling, countdown, AI recommendation |
| `flutter_app/lib/screens/taxi_request_screen.dart` | 280+ | Pickup + Dropoff (LocationSearchWidget × 2), passengers, budget slider |
| `flutter_app/lib/screens/taxi_bid_screen.dart` | 370+ | Live bid list, countdown, AI recommendation card |
| `flutter_app/lib/screens/taxi_confirm_screen.dart` | 200+ | Animated confirmation with elastic scale + fade |

### Modified Files
| File | Changes |
|------|---------|
| `server/app/main.py` | Added `taxi_booking_router` import + `include_router()` |
| `flutter_app/lib/main.dart` | Added `TaxiService` provider + `/taxi/request` route |
| `flutter_app/lib/screens/home_screen.dart` | Added `_TaxiCard` after `_FoodDeliveryCard` |

## Key Patterns

### Backend Router Pattern
```python
# taxi_booking.py — follows food_delivery.py pattern exactly
# 4 endpoints: request, bid, bids, select
# JSON file persistence: taxi_rides.json
# WebSocket broadcast via food_connections dict pool
```

### Service Pattern
```dart
// taxi_service.dart — ChangeNotifier with:
// - Location fields (pickupLat/Lng, dropoffLat/Lng)
// - setPickupLocation() / setDropoffLocation()
// - createRideRequest() → polling → bid list
// - listenForBids() — 5s poll timer
// - selectBid() — confirm + stop timers
// - hermesRecommendation() — sync scoring
// - Countdown: 300s timer
```

### Screen Pattern (triplet)
```
Request:  LocationSearch (pickup) + LocationSearch (dropoff) + passengers + budget → POST
Bid:      Ride info banner + countdown + AI rec + bid cards with Select button → POST select
Confirm:  Elastic animation + driver summary + "Back to Home" button
```

### LocationSearchWidget Dual-Instance Pattern
```dart
// Two independent instances on same screen
LocationSearchWidget(
  hintText: 'Where should we pick you up?',
  onLocationSelected: (loc) => _pickupLocation = loc,
),
LocationSearchWidget(
  hintText: 'Where are you going?',
  onLocationSelected: (loc) => _dropoffLocation = loc,
),
```

### Build Error — Geolocator API Mismatch
When facing `No named parameter with the name 'locationSettings'`:
- Cause: geolocator 11.1.0 removed `locationSettings` param
- Fix: use `desiredAccuracy: LocationAccuracy.high, timeLimit: Duration(seconds: 15)`
- ⚠️ WASM builds fail with geolocator_web (dart:html dependency) — use JS target

## Deployment
```
cd flutter_app && flutter build web --no-tree-shake-icons
cp -r build/web/* /var/www/html/
pm2 restart dada-ai-server --update-env
```
