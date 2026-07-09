# Massage Implementation — 2026-05-17

## Completed In This Session

### Backend: `routers/massage_booking.py`
```
POST /massage/request     — Create service request (address, lat/lng, service_type, duration, budget)
POST /massage/bid/{id}    — Therapist submits a bid
GET  /massage/bids/{id}   — List bids for a request
POST /massage/select/{id} — Customer confirms a therapist
```

**Models:**
- `MassageRequestIn`: address, lat/lng, service_type (Deep Tissue/Swedish/Thai/Sports/Aromatherapy), duration_minutes, max_budget
- `MassageBidIn`: therapist_id/name, price, estimated_minutes, message, rating, specialties[]

**Persistence:** `massage_bookings.json` (file-based, same pattern as taxi/food)

### Flutter Service: `services/massage_service.dart`
- ChangeNotifier with full lifecycle: createRequest → listenForBids → selectBid
- All state: location, serviceType, duration, budget, bids, countdown
- `hermesRecommendation()` — sync AI recommendation based on price/rating/ETA

### Flutter Screen: `screens/massage_request_screen.dart`
- **Service Type Grid:** 5 types (Deep Tissue, Swedish, Thai, Sports, Aromatherapy) with icons
- **Duration Picker:** Slider (30-180 min) + +/- buttons
- **Location:** LocationSearchWidget (reusable)
- **Budget:** Slider ($20-$300)

### Flutter Screen: `screens/massage_bid_screen.dart`
- Ride info banner (service type, duration, address)
- Countdown bar (300s with color transitions)
- AI recommendation card
- Bid list with therapist avatar, rating, specialties, price
- Select dialog → MassageConfirmScreen

### Flutter Screen: `screens/massage_confirm_screen.dart`
- Success animation (elastic scale + fade)
- Therapist details card
- "Back to Home" button

### Integration
- `main.dart`: `MassageService()` provider, `/massage/request` route
- `home_screen.dart`: `_MassageCard()` with purple-pink gradient + `Icons.spa`
- Card tagline: "Name your price · Therapists bid · Relax!"

## Key Differences from Taxi/Food

| Feature | Taxi | Massage |
|---------|------|---------|
| Service selection | — (just passengers) | 5 service types in grid |
| Duration | — | 30-180 min slider |
| Locations | Pickup + Dropoff (2 widgets) | Single address |
| Icon | `directions_car` | `spa` |
| Gradient | Green-Teal | Purple-Pink |

## Service Registration Pattern (main.dart)

```dart
// 1. Import
import 'services/massage_service.dart';
import 'screens/massage_request_screen.dart';
import 'screens/massage_bid_screen.dart';
import 'screens/massage_confirm_screen.dart';

// 2. Provider
ChangeNotifierProvider(create: (_) => MassageService()),

// 3. Route
'/massage/request': (_) => const MassageRequestScreen(),
```

## Home Card Pattern (home_screen.dart)

```dart
// Add after existing cards in _buildBody
_MassageCard(),
const SizedBox(height: 8),

// Add _MassageCard class (140px height, gradient, icon, tagline, arrow)
```

## Building & Deploying

```bash
cd /root/DADA-AI/flutter_app
/opt/flutter/bin/flutter build web --no-tree-shake-icons
cp -r build/web/* /var/www/html/
```
