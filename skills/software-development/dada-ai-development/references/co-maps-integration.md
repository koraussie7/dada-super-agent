# Organic Maps / CoMaps Integration (Flutter)

## Overview

DADA-AI now includes offline vector maps powered by the **CoMaps** rendering engine (same engine as Organic Maps) via the `agus_maps_flutter` package. Plus deep-link fallbacks to **Organic Maps** and **OsmAnd** apps.

## Architecture

```
In-App Map: agus_maps_flutter (CoMaps C++ engine)
    ↓
Fallback: Deep link to Organic Maps (om://) or OsmAnd (osmand://)
    ↓
Web fallback: Google Maps (organicmaps) / OpenStreetMap (osmand)
```

## Dependencies (pubspec.yaml)

```yaml
dependencies:
  agus_maps_flutter: ^0.1.23    # CoMaps/Organic Maps engine wrapper
  flutter_map: ^7.0.2           # Lightweight OSM tile fallback
  latlong2: ^0.9.1             # LatLng types for flutter_map
  url_launcher: ^6.2.6          # For deep links (already present)
```

Also requires SDK bump: `sdk: ^3.6.0` (agus_maps_flutter min)

## Key Files

- `lib/screens/map_screen.dart` — Main map screen with CoMaps widget + bottom controls
- `lib/widgets/map_deeplink.dart` — Deep link utility for Organic Maps & OsmAnd

## Map Screen Structure

```
AppBar:    [App Title]              [OM ↗] [OsmAnd ↗]
Body:      CoMaps/AgusMapWidget (full-screen)
Controls:
  Row 1:   [📍 My Location] [🔍 Search] [📥 Download Map]
  Row 2:   CoMaps | OSM | Organic Maps ↗ | OsmAnd ↗
```

## CoMaps/AgusMaps Setup

```dart
import 'package:agus_maps_flutter/agus_maps_flutter.dart' as agus;
import 'package:agus_maps_flutter/mwm_storage.dart';

final _mapController = agus.AgusMapController();

// Init
final appDir = await getApplicationDocumentsDirectory();
final mapsDir = '${appDir.path}/maps';
await MwmStorage.ensureDir(mapsDir);
_mapController.registerMwmFolder(mapsDir);

// Widget
agus.AgusMapWidget(
  controller: _mapController,
  initialLat: 37.5665,  // Seoul default
  initialLon: 126.9780,
  initialZoom: 12,
)
```

## Deep Link Patterns

### Organic Maps (`MapDeepLink.openOrganicMaps`)

```
Primary:  om://open?lat=...&lon=...&zoom=...
Fallback: ge0://?lat=...&lon=...&z=...&name=...
Web:      https://www.google.com/maps?q=lat,lon
```

### OsmAnd (`MapDeepLink.openOsmAnd`)

```
Primary:  osmand://map?lat=...&lon=...&z=...&title=...
Web:      https://www.openstreetmap.org/?mlat=...&mlon=...
```

### App Store Links

```dart
// Organic Maps
iOS: https://apps.apple.com/app/organic-maps/id1567437057
Android: https://play.google.com/store/apps/details?id=app.organicmaps

// OsmAnd
iOS: https://apps.apple.com/app/osmand/id934850257
Android: https://play.google.com/store/apps/details?id=net.osmand
```

## Bottom Navigation

Map screen added as index 11 (second row, before Settings):

```dart
_allItems: [
  ...
  _NavItem(Icons.hub_rounded, '블록체인'),    // 10
  _NavItem(Icons.map_rounded, '지도'),         // 11 ← NEW
  _NavItem(Icons.settings, '설정'),            // 12
]
_screens: [
  ...
  BlockchainStatusScreen(),
  MapScreen(),     // 11 ← NEW
  SettingsScreen(),
]
_row2Indices = [4, 5, 6, 7, 8, 9, 10, 11, 12]; // 12 items now
```

## Platform Config

agus_maps_flutter requires:
- **iOS 15.6+** — set in `ios/Podfile`: `platform :ios, '15.6'`
- **macOS 12.0+** — set in `macos/Podfile`: `platform :osx, '12.0'`

## References

- CoMaps engine: https://codeberg.org/comaps/comaps
- Agus Maps Flutter: https://github.com/agus-works/agus-maps-flutter
- Organic Maps API: https://omaps.app/api
- Organic Maps GitHub: https://github.com/organicmaps/organicmaps
- OsmAnd GitHub: https://github.com/osmandapp/OsmAnd
