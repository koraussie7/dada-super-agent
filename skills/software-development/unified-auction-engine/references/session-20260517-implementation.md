# Session: 2026-05-17 — Taxi + Massage + Google Maps API Key

## What was done

### 🚗 Taxi System (full implementation)
- **Backend**: `server/app/routers/taxi_booking.py` — 4 endpoints (request, bid, bids, select)
- **Service**: `flutter_app/lib/services/taxi_service.dart` — ChangeNotifier with polling, AI recommendation
- **Screens**: 
  - `taxi_request_screen.dart` — Pickup + Dropoff with LocationSearchWidget, passengers counter, budget slider
  - `taxi_bid_screen.dart` — Real-time bid list, countdown, AI recommendation, driver card with car info
  - `taxi_confirm_screen.dart` — Success animation, driver details, back to home
- **Home**: `_TaxiCard` (green-teal gradient, `Icons.directions_car`)
- **Routes**: `/taxi/request` in main.dart

### 💆 Massage System (full implementation)
- **Backend**: `server/app/routers/massage_booking.py` — 4 endpoints
- **Service**: `flutter_app/lib/services/massage_service.dart` — ChangeNotifier with service type + duration
- **Screens**:
  - `massage_request_screen.dart` — 5 service type grid (Deep Tissue/Swedish/Thai/Sports/Aromatherapy), duration picker (30-180min), LocationSearchWidget
  - `massage_bid_screen.dart` — Same bid pattern as Taxi
  - `massage_confirm_screen.dart` — Same confirmation pattern
- **Home**: `_MassageCard` (purple-pink gradient, `Icons.spa`)
- **Routes**: `/massage/request` in main.dart

### 🔑 Google Maps API Key fully functional
- Key: AIzaSyDuvRzNI1RjGI_f-wvAmxZ0sN6kf2-3RYI
- Places API ✅, Geocoding API ✅, Reverse Geocode ✅
- **Important fix**: Removed `types=address` restriction for Korean addresses
- **Key lesson**: Korean region names return ZERO_RESULTS with `types=address`. Without it, "Gangnam Seoul" → 5 results.

### 🔧 Hotel status
- Screens exist (`hotel_request_screen.dart`, `hotel_bid_screen.dart`, `hotels_screen.dart`)
- Backend exists (`hotel_booking.py`)
- **Missing**: LocationSearchWidget integration, home screen card
- The `_locationController` TextEditingController in hotel_request_screen needs replacing with LocationSearchWidget

## Files created

```
server/app/routers/taxi_booking.py        (new)
server/app/routers/massage_booking.py     (new)
flutter_app/lib/services/taxi_service.dart        (new)
flutter_app/lib/services/massage_service.dart      (new)
flutter_app/lib/screens/taxi_request_screen.dart   (new)
flutter_app/lib/screens/taxi_bid_screen.dart       (new)
flutter_app/lib/screens/taxi_confirm_screen.dart   (new)
flutter_app/lib/screens/massage_request_screen.dart (new)
flutter_app/lib/screens/massage_bid_screen.dart     (new)
flutter_app/lib/screens/massage_confirm_screen.dart (new)
```

## Files modified
```
server/app/main.py                              (location + taxi + massage routers)
server/app/routers/location.py                  (region=kr, removed types=address)
flutter_app/lib/main.dart                        (providers + routes)
flutter_app/lib/screens/home_screen.dart         (Taxi + Massage cards)
server/.env                                      (Google Maps API key)
```
