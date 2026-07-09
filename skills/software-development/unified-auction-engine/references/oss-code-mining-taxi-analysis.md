# OSS Taxi/Ride-Hailing Code Mining Analysis

> Session 2026-05-14: Deep source-code audit of 10+ open-source taxi/ride-hailing projects for injection into DADA Flutter app (PocketBase backend, flutter_map/OSM).

## Methodology (reusable)

1. **Search** — GitHub Topics (`uber-clone`, `ride-hailing`, `taxi-app`), sort by stars or recently updated
2. **Stack filter** — Prioritize Flutter/Dart for frontend code injection, Node.js/Go for backend patterns
3. **Repo triage** — Check commit recency, README features, directory structure
4. **Source code extraction** — Read in order: `models/*` → `services/*` → `methods/*` → `pages/*` → backend
5. **Dependency mapping** — Map foreign stack (Firebase, Google Maps, MongoDB) → target stack (PocketBase, OSM/MapLibre, PocketBase Realtime)
6. **Injection plan** — Categorize: COPY (direct reuse), ADAPT (rename/path changes), REFERENCE (architecture only)

## Analyzed Projects

### Tier 1: Flutter Frontend Injection

| Project | Stars | Updated | Stack | Injectability |
|---------|-------|---------|-------|:-----------:|
| **offfahad/uber-clone** | 43 | 5mo ago | Flutter + Firebase | **90%** — 15+ files |
| **Taluxi Open Source** | 90 | 2yr ago | Flutter + GAE + Node.js | **60%** — packages |
| **fu_uber** | 287 | 6yr ago | Flutter (dummy) | **20%** — UI ref only |

### Tier 2: Backend Injection

| Project | Stars | Updated | Stack | Injectability |
|---------|-------|---------|-------|:-----------:|
| **Ovikl** | 19 | 6yr ago | Node.js + MongoDB + Redis + TCP | **80%** — 12+ APIs |
| **SaiKrishnaMulukutla/uber** | 7 | 1wk ago | Go + Kafka + Redis GEO + PostgreSQL | **40%** — architecture |
| **Crab_Mobile_Flutter** | 0 | 14hr ago | Flutter + NestJS + K8s | **50%** — super-app structure |

### Tier 3: Reference Only

| Project | Reason |
|---------|--------|
| **LibreTaxi** (3.9k⭐) | Go + Telegram Bot — NO mobile UI, not injectable |
| **city-cab** | Flutter + Firebase — learning only, 2yr old |

---

## 🔥 Concrete Code Injection Points

### 1. offfahad/uber-clone — Flutter (Highest Priority)

**Full directory structure (100% compatible):**
```
uber_users_app/lib/
├── models/
│   ├── user_model.dart            ← COPY: UserModel class
│   ├── address_models.dart        ← COPY: lat/lng/address model
│   ├── online_nearby_drivers.dart ← COPY: driver location/status
│   ├── direction_details.dart     ← COPY: distance/duration/polyline
│   └── prediction_model.dart      ← ADAPT: Google Place → OSM Nominatim
├── methods/
│   └── common_methods.dart (180L) ← COPY: fare calc, geo→address, directions API
├── pages/
│   ├── home_page.dart (400+L)     ← ADAPT: Google Maps → flutter_map
│   └── search_destination_place.dart ← ADAPT: Google Places → OSM
└── widgets/
    ├── bid_dialog.dart            ← ⭐ COPY: inDrive price negotiation UI
    ├── payment_dialog.dart
    └── info_dialog.dart
```

**Key function — fare calculation (copy-paste ready):**
```dart
calculateFareAmount(DirectionDetails details, {double surge = 1.0}) {
  double perKm = 20, perMin = 15, base = 150, bookingFee = 50, minimum = 200;
  double total = base +
      (details.distanceValueDigit! / 1000) * perKm +
      (details.durationValueDigit! / 60) * perMin +
      bookingFee;
  total *= surge;
  return (total < minimum ? minimum : total).toStringAsFixed(0);
}
```

**Key function — Google Directions → OSRM replacement:**
```dart
// Original: maps.googleapis.com/maps/api/directions/json
// DADA replacement: https://router.project-osrm.org/route/v1/driving/
//   {srcLng},{srcLat};{dstLng},{dstLat}?
//   overview=full&geometries=geojson&steps=true
```

### 2. Ovikl — Node.js Backend (80% API injection)

**REST API endpoints (all POST, urlencoded):**
| Endpoint | Logic | DADA Target |
|----------|-------|-------------|
| `/login` | email + hashedKey → user + zone | `pb.authWithPassword()` |
| `/register` | create user + email verify | `pb.collection('users').create()` |
| `/register2` | update user profile/password | `pb.collection('users').update()` |
| `/user` | user info + config + vehicles | `pb.collection('users').getOne()` |
| `/tcp_server` | load-balanced server address | PocketBase Realtime |
| `/trip` | update trip state | `pb.collection('trips').update()` |
| `/trip_locations` | driver GPS trace | `pb.collection('driver_locations')` |

**Real-time TCP events (tcp.js, 400+L):**
```
login → userInfo → location → selectedDriver → driverConfirmed
→ driverCancel → clientCancel → startTrip → finishTrip → tripMessage
```
DADA mapping: Each event → `pb.collection('trips').subscribe('*')` filter

**Vehicle types array (copy-paste):**
```javascript
vehicles = [
  {type:"scooter", name:"Scooter"},
  {type:"limousine", name:"Limousine car"},
  {type:"taxi", name:"Taxi"},
  {type:"bus", name:"Bus"},
  {type:"truck", name:"Truck"},
  {type:"tuktuk", name:"Tuktuk"},
  {type:"pickup", name:"Pickup"},
  {type:"bike", name:"Bike"}
];
```

### 3. Taluxi — Flutter Packages + Node.js Microservice

**Backend microservice (TypeScript → DADA Python):**
```
driver_location_manager/src/
├── main.ts              ← HTTP server + periodic cleanup
├── server/router.ts     ← route handlers
└── data/
    └── inMemoryCoordinatesRepository.ts  ← in-memory GPS store
```

**Shared Flutter packages:**
```
packages/production/
├── network_communication/     ← HTTP client wrapper
└── real_time_location/        ← GPS tracking abstraction
```

### 4. SaiKrishnaMulukutla/uber — Go Backend (Architecture)

**Event-driven architecture mapping:**
| Kafka Topic | DADA Equivalent |
|-------------|----------------|
| `RideRequested` | trip created in PocketBase |
| `DriverAssigned` | trip.driverId set |
| `RideStarted` | trip.status = 'started' |
| `RideCompleted` | trip.status = 'completed' |
| `PaymentProcessed` | payment record created |

**Redis GEO → PocketBase alternative:**
- OSS GEO queries not supported in PocketBase natively
- Workaround: `pb.collection('drivers').getList(filter: 'active=true')` + client-side Haversine
- Or: PostGIS if using PostgreSQL backend for PocketBase

### 5. Crab_Mobile_Flutter — Super-app structure (Future)

```
apps/
├── flutter_app/features/ride_hailing/  ← DADA taxi
├── flutter_app/features/food_delivery/  ← DADA food
└── react_admin/                         ← DADA admin dashboard
services/                                 ← NestJS microservices
├── api-gateway/
├── ride-service/
├── payment-service/
├── notification-service/
└── location-service/
```

## Dependency Mapping Cheat Sheet

| OSS Dependency | DADA Replacement |
|----------------|------------------|
| Firebase Auth | `pocketbase_auth()` |
| Firebase Realtime DB | PocketBase `subscribe('*')` |
| Google Maps | `flutter_map` + OpenStreetMap tiles |
| Google Directions API | OSRM (`router.project-osrm.org`) |
| Google Places API | Nominatim (`nominatim.openstreetmap.org`) |
| Google GeoCoding | Nominatim reverse |
| MongoDB | PocketBase collections |
| Redis Pub/Sub | PocketBase Realtime API |
| Firebase Cloud Messaging | PocketBase push/webhook |
| Firebase GeoFire | PocketBase query + client-side Haversine |
| Stripe (PK currency) | tosspayments/portone (KR) or iamport |

## Pitfalls

1. **Dependency freshness**: Ovikl (6yr old) uses deprecated MongoDB driver APIs; offfahad/uber-clone (2yr) uses older Firebase patterns. Always check `pubspec.yaml` / `package.json` before porting.
2. **License check**: Ovikl (MIT ✅), offfahad/uber-clone (no LICENSE ⚠️ — check before commercial use), LibreTaxi (custom ⚠️)
3. **Google Maps API keys**: offfahad/uber-clone hardcodes `googleMapKey = ""` — need valid key for actual use, or replace with OSM entirely
4. **Platform lock-in**: Firebase-specific code (Geofire, Firebase Database listeners) needs full rewrite for PocketBase
5. **Claim verification**: README claims don't always match reality. Always verify by reading actual source code before planning injection
6. **Android/iOS-only packages**: Some Flutter packages (geolocator_web issues, flutter_polyline_points) don't work on web — check `flutter build web` compatibility
