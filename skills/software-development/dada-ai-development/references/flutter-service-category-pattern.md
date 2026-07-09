# Adding a New Service Category to DADA Flutter App

Pattern for adding a new vertical/service category (e.g., OnlyFans, Dating, Food Delivery, Taxi) to the DADA-AI Flutter app.

## Overview — 6 Steps

```
┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
│ Service   ││ Screen(s) ││ Provider  ││ Route    ││ Home Card││ Drawer   │
│ Layer     ││          ││          ││          ││          ││ Item     │
└──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘
```

## Step 1: Create Service Layer

`lib/services/xxx_service.dart` — extends `ChangeNotifier`:

```dart
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:flutter/foundation.dart';

class OnlyFansService extends ChangeNotifier {
  static const String _baseUrl = 'https://api.example.com/api/v1';

  String? _token;
  List<Creator> _creators = [];
  bool _loading = false;
  String? _error;

  bool get isLoggedIn => _token != null;
  List<Creator> get creators => _creators;
  // ... getters, API methods, data models
}
```

**Pattern:** Always extend `ChangeNotifier` and call `notifyListeners()` after state changes + use `context.watch<Service>()` on the Flutter side.

## Step 2: Create Screen(s)

`lib/screens/xxx_screen.dart` — main screen:

```dart
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../services/xxx_service.dart';

class XxxScreen extends StatefulWidget {
  const XxxScreen({super.key});

  @override
  State<XxxScreen> createState() => _XxxScreenState();
}

class _XxxScreenState extends State<XxxScreen> {
  @override
  Widget build(BuildContext context) {
    final svc = context.watch<XxxService>();
    // Build UI
  }
}
```

**Pattern:** Use `StatefulWidget` when screen has controllers or TabController; use `StatelessWidget` with `context.watch<>()` for simple screens.

## Step 3: Register Provider in `main.dart`

Add import + `ChangeNotifierProvider`:

```dart
// Import
import 'screens/xxx_screen.dart';
import 'services/xxx_service.dart';

// In MultiProvider list:
ChangeNotifierProvider(create: (_) => XxxService()),
```

**Pattern:** Place alongside existing providers (alphabetical or grouped). For services with constructor deps, use `ctx.read<P2PService>()`.

## Step 4: Add Route in `main.dart`

```dart
routes: {
  '/xxx': (_) => const XxxScreen(),
  // ... other routes
}
```

**Pattern:** Route names use kebab-case path format: `/xxx` for main screen, `/xxx/action` for subscreens.

## Step 5: Add Home Screen Card

`lib/screens/home_screen.dart` — Add in the build method after existing cards:

```dart
// ── OnlyFans Creator Subscription Card ──
_OnlyFansCard(),
const SizedBox(height: 8),
```

And add the widget class following the existing card pattern (e.g., `_SparkMatchCard`, `_FoodDeliveryCard`):

```dart
// ── OnlyFans Creator Subscription Card ──

class _OnlyFansCard extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    final svc = context.watch<OnlyFansService>();
    final isLoggedIn = svc.isLoggedIn;

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 8),
      child: GestureDetector(
        onTap: () => Navigator.pushNamed(context, '/onlyfans'),
        child: Container(
          height: 140,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(24),
            gradient: const LinearGradient(
              colors: [Color(0xFF8B5CF6), Color(0xFFF02C56)],
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
            ),
            // ... shadow, decorative circles, icon, text, arrow
          ),
          child: Stack(children: [
            // Decorative circles
            Positioned(right: -20, top: -20, child: Container(
              width: 100, height: 100,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: Colors.white.withValues(alpha: 0.08),
              ),
            )),
            Positioned(left: -10, bottom: -10, child: Container(
              width: 60, height: 60,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: Colors.white.withValues(alpha: 0.06),
              ),
            )),
            // Content: icon circle + text + subtitle + arrow
            Padding(
              padding: const EdgeInsets.all(20),
              child: Row(children: [
                Container(
                  width: 56, height: 56,
                  decoration: BoxDecoration(
                    color: Colors.white.withValues(alpha: 0.2),
                    shape: BoxShape.circle,
                  ),
                  child: const Icon(Icons.favorite, color: Colors.white, size: 28),
                ),
                const SizedBox(width: 16),
                Expanded(child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const Text('OnlyFans ❤️',
                      style: TextStyle(color: Colors.white, fontSize: 22, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 4),
                    Text(isLoggedIn ? '$creatorCount creators' : 'Sign in to subscribe',
                      style: TextStyle(color: Colors.white.withValues(alpha: 0.85), fontSize: 14)),
                  ],
                )),
                Icon(Icons.arrow_forward_ios, color: Colors.white.withValues(alpha: 0.7), size: 18),
              ]),
            ),
          ]),
        ),
      ),
    );
  }
}
```

**Pattern:** Each card has:
- `LinearGradient` background with matching `BoxShadow` color
- Two decorative circles (Positioned top-right and bottom-left)
- Icon circle (56x56) + text column + arrow icon
- Import the service at top: `import '../services/xxx_service.dart';`

### Home Screen Card Gradient Reference

| Card | Gradient Colors | Icon |
|------|----------------|------|
| SparkMatch | `#D6336C` → `#6C63FF` | `Icons.favorite` |
| Food Delivery | `#6366F1` → `#A855F7` | `Icons.delivery_dining` |
| Taxi | `#22C55E` → `#06B6D4` | `Icons.directions_car` |
| Massage | `#A855F7` → `#EC4899` | `Icons.spa` |
| Hotel | `#F59E0B` → `#EF4444` | `Icons.hotel` |
| OnlyFans | `#8B5CF6` → `#F02C56` | `Icons.favorite` |

## Step 6: Add Drawer Menu Item

`lib/widgets/animated_drawer.dart` — Add a `_DrawerItem` to the existing `_items` list:

```dart
_DrawerItem(
  label: 'OnlyFans',
  icon: Icons.favorite_rounded,
  routeName: '/onlyfans',
  category: DrawerCategory.services,
  accentColor: const Color(0xFFF02C56),
),
```

**Pattern:** Place under the appropriate `DrawerCategory` (services, hyperspace, or more). Use matching accent color with the home card gradient.

## Verification Checklist

After making all changes, run from `/root/DADA-AI/flutter_app`:

```bash
# 1. Full analyze for errors
flutter analyze lib/services/xxx_service.dart lib/screens/xxx_screen.dart lib/main.dart 2>&1 | grep -E "error|warning"

# 2. Provider registration check
grep -q "XxxService" lib/main.dart && echo "✅ Provider registered"

# 3. Route check
grep -q "'/xxx'" lib/main.dart && echo "✅ Route registered"

# 4. Home screen card check
grep -q "_XxxCard" lib/screens/home_screen.dart && echo "✅ Home card added"

# 5. Drawer item check
grep -q "/xxx" lib/widgets/animated_drawer.dart && echo "✅ Drawer item added"
```

## Common Pitfalls

- **`isDark` variable scope**: When using `isDark = Theme.of(context).brightness == Brightness.dark` in a StatefulWidget's `build()` method, it's not accessible from other methods. Either define it locally in each method, or use `final isDark = Theme.of(context).brightness == Brightness.dark;` inside each method that needs it.
- **`ProviderNotFoundException`**: Happens when the service is used in a screen via `context.watch<>()` but not registered in `main.dart`'s `MultiProvider`. Always register before navigating.
- **Home card `context.watch<>()`**: The home screen uses `context.watch<OnlyFansService>()` which rebuilds the card when service state changes. Ensure the service is registered as a Provider in `main.dart`.
- **Drawer route without screen**: When adding a drawer menu item, ensure the route exists in `main.dart` and the screen file exists. Use the audit script in `references/flutter-provider-audit.md`.
- **Multiple `withValues(alpha:)` calls in one widget tree**: Dart 3 allows chaining but the alpha modifier pattern (`Colors.white.withValues(alpha: 0.08)`) must replace the deprecated `withOpacity()`.
