# Flutter 3.44 + maplibre_gl 0.26.1 Migration Notes

## Environment

- Flutter 3.44.0 (stable)
- maplibre_gl 0.26.1
- Dart SDK: bundled with Flutter 3.44

## SDK API Changes

### CupertinoPageTransitionsBuilder

**Problem:** `undefined_method` error — "The method 'CupertinoPageTransitionsBuilder' isn't defined for the type 'AppTheme'"

**Cause:** In Flutter 3.44, `CupertinoPageTransitionsBuilder` was removed from `package:flutter/material.dart` and moved to `package:flutter/cupertino.dart`.

**Fix:** Add explicit import:
```dart
import 'package:flutter/cupertino.dart';
```

### Color.value → toARGB32()

**Problem:** `'value' is deprecated` — "Use component accessors like .r or .g, or toARGB32 for an explicit conversion"

**Fix:**
```dart
// Before
color.value.toRadixString(16)

// After
color.toARGB32().toRadixString(16)
```

Note: `toARGB32()` returns a 32-bit int with alpha in the highest 8 bits (AARRGGBB format). If you need RGB only, strip the first 2 hex chars.

### withOpacity → withValues

**Problem:** `'withOpacity' is deprecated` — "Use .withValues() to avoid precision loss"

**Fix:**
```dart
// Before
Colors.white.withOpacity(0.5)

// After
Colors.white.withValues(alpha: 0.5)
```

### DeviceOrientation requires services.dart import

**Problem:** `Undefined name 'DeviceOrientation'` — `DeviceOrientation.portraitUp` used in a ChewieController config but the enum is not imported.

**Fix:** Add the import:
```dart
import 'package:flutter/services.dart';
```

Used with Chewie:
```dart
ChewieController(
  // ...
  deviceOrientationsAfterFullScreen: const [
    DeviceOrientation.portraitUp,
    DeviceOrientation.landscapeLeft,
    DeviceOrientation.landscapeRight,
  ],
)
```

### Switch Widget — activeThumbColor → WidgetStateProperty

**Problem:** `'activeThumbColor' is not a named parameter` and `'Color' can't be assigned to 'WidgetStateProperty<Color?>?'`

**Fix:**
```dart
// Before
Switch(
  activeThumbColor: const Color(0xFF0088cc),
)

// After
Switch(
  thumbColor: WidgetStateProperty.all<Color?>(const Color(0xFF0088cc)),
)
```

`activeTrackColor` similarly → `trackColor: WidgetStateProperty.all<Color?>(...)`.

## maplibre_gl 0.25.x vs 0.26.x API Differences

### Version pinning when reverting old code

When the committed source expects maplibre_gl 0.25.x but the pub resolver pulls 0.26.x+:

```bash
flutter pub add maplibre_gl:^0.25.0
```

Check which version is actually installed:
```bash
python3 -c "import yaml; d=yaml.safe_load(open('pubspec.lock')); print(d['packages']['maplibre_gl']['version'])"
```

### MapLibreMap gesture parameter names

| Parameter | 0.25.x | 0.26.x+ |
|-----------|--------|---------|
| Scroll | `scrollGesturesEnabled` | REMOVED |
| Zoom | `zoomGesturesEnabled` | REMOVED |
| Rotate | `rotateGesturesEnabled` | REMOVED |
| Tilt | `tiltGesturesEnabled` | REMOVED |
| Compass | `compassEnabled` | `compassEnabled` |

```dart
// 0.25.x
MapLibreMap(
  scrollGesturesEnabled: true,
  zoomGesturesEnabled: true,
  rotateGesturesEnabled: true,
  tiltGesturesEnabled: true,
)

// 0.26.x+ (params removed — map is interactive by default)
MapLibreMap(
  // gesture params no longer exist
)
```

### CameraUpdate.newLatLngBounds

```dart
// 0.25.x — named padding params
CameraUpdate.newLatLngBounds(bounds, left: padding, top: padding, right: padding, bottom: padding)

// 0.26.x+ — single positional arg (padding removed from constructor)
CameraUpdate.newLatLngBounds(bounds)
```

### Symbol management: String ID → Symbol object

In maplibre_gl 0.25.x, `removeSymbol` expects a maplibre `Symbol` object, not a String ID.
`addSymbol()` returns `Future<Symbol>` which should be captured for later removal.

```dart
// 0.25.x — store Symbol objects
final List<Symbol> _addedSymbols = [];

final symbol = await _controller!.addSymbol(SymbolOptions(...));
_addedSymbols.add(symbol);

// Remove all at once:
await _controller?.removeSymbols(_addedSymbols);

// Remove one:
await _controller?.removeSymbol(symbol);
```

## Dart Language Patterns

### Private class visibility

Private classes (prefixed with `_`) cannot be used as type arguments outside their defining file/library.

**Fix when a private State class needs to be referenced from another file:**
1. Rename the class: `_FooState` → `FooState`
2. Update `createState()` return: `=> _FooState()` → `=> FooState()`
3. Update all consumers: `GlobalKey<_FooState>` → `GlobalKey<FooState>`

## Common Icons Issues

- `Icons.distance` does not exist in Material Icons
- Use `Icons.straighten` for distance/ruler, or `Icons.near_me` for location
