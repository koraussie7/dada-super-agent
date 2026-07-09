# Liberty Market — InDriver-Style Auction Marketplace

## Architecture
- `lib/screens/liberty_market_screen.dart` — replaces Hotels tab in bottom nav
- Split layout: left = `FlutterMap` (OpenStreetMap), right = orders list
- 4 category tabs: Food Delivery, Taxi / Ride, Massage & Spa, Hotel Booking

## FlutterMap v7 API Notes
- Use `initialCenter`/`initialZoom` (NOT `center`/`zoom` — changed in v7)
- Tile layer: `https://tile.openstreetmap.org/{z}/{x}/{y}.png`
- MarkerLayer with custom markers (price indicators, category-colored)

## Layout
- `AppBar` with title "Liberty Market" + subtitle "통합 경매 마켓플레이스" + live indicator
- Category row: 4 `AnimatedContainer` tabs with icon + label, selected state has colored border/background
- Main body: `Row` with `flex: 3` (map) + `flex: 2` (orders list)
- Map overlay: FAB (Post Order) + category badge showing active count
- Orders: cards with user, price, distance, bids count, rating

## Dependencies (already in pubspec.yaml)
- `flutter_map: ^7.0.2`
- `latlong2: ^0.9.1`
- Dart imports:
  ```dart
  import 'package:flutter_map/flutter_map.dart';
  import 'package:latlong2/latlong.dart';
  ```

## Pitfalls
- **FlutterMap v7 API changed**: `MapOptions` uses `initialCenter`/`initialZoom` instead of `center`/`zoom`. Using old parameter names causes compile error.
- **OpenStreetMap tiles are free** but have usage limits. For production, consider CartoDB dark tiles: `https://a.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png`
