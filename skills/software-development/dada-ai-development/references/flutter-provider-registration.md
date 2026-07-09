# Flutter Provider Registration: Blank Screen Debugging

## Symptom
A screen renders as blank/empty — no content, no error visible. This happens when a screen uses `context.watch<T>()` or `context.read<T>()` for a type `T` that is NOT registered in the widget tree's `MultiProvider` or `ChangeNotifierProvider`.

In release mode, Flutter swallows the `ProviderNotFoundException`, so the user sees a blank screen instead of an error.

## Root Cause (DADA-AI-specific)
The `SettingsScreen` at `/root/DADA-AI/flutter_app/lib/screens/settings_screen.dart` requires these providers:

| Type | Where used | Why |
|------|-----------|-----|
| `P2PService` | `context.watch<P2PService>()` | Peer connection status, peer count |
| `LibertyBridge` | `context.watch<LibertyBridge>()` | Peer ID display |
| `ValueNotifier<ThemeMode>` | `context.watch<ValueNotifier<ThemeMode>>()` | Theme toggle |

These were NOT in `main.dart`'s `MultiProvider`. The existing providers only covered `DatingService`, `FoodDeliveryService`, `TaxiService`, `MassageService`, `LocationService`.

## The Fix (applied 2026-05-18)

### 1. Add imports in `main.dart`:
```dart
import 'services/p2p_service.dart';
import 'services/chat_service.dart';
import 'services/liberty_bridge.dart';
```

### 2. Add providers in the MultiProvider block:
```dart
MultiProvider(
  providers: [
    ChangeNotifierProvider(create: (_) => P2PService()),
    ChangeNotifierProvider(create: (_) => ChatService()),
    // ... existing providers ...
    ChangeNotifierProvider(create: (_) => ValueNotifier<ThemeMode>(ThemeMode.dark)),
    ChangeNotifierProvider(create: (ctx) => LibertyBridge(
      ctx.read<P2PService>(),
      ctx.read<ChatService>(),
    )),
  ],
)
```

### 3. Fix the theme watching pattern
**Before** (wrong — `ThemeMode` is an enum, not a provider type):
```dart
final themeMode = context.watch<ThemeMode>();
```

**After** (correct):
```dart
final themeNotifier = context.watch<ValueNotifier<ThemeMode>>();
final themeMode = themeNotifier.value;
```

### 4. Connect themeMode to MaterialApp
Wrap the `MaterialApp` in a `Consumer<ValueNotifier<ThemeMode>>` so theme changes propagate:

```dart
child: Consumer<ValueNotifier<ThemeMode>>(
  builder: (context, themeNotifier, _) => MaterialApp(
    ...
    theme: _buildLightTheme(),
    darkTheme: _buildDarkTheme(),
    themeMode: themeNotifier.value,
  ),
),
```

Split the old `_buildTheme()` into `_buildLightTheme()` and `_buildDarkTheme()` methods.

## Debugging Checklist (for any blank screen)

1. **Check the console** (Chrome DevTools → Console) for `ProviderNotFoundException` or `Error: could not find the correct provider`
2. **Trace the widget's `context.watch<T>()` calls** — every type used in `context.watch<>()` or `context.read<>()` must have a matching provider ancestor
3. **Check constructor dependencies** — services like `LibertyBridge(this._p2p, this._chat)` may themselves depend on other providers
4. **Verify the `import` paths** — make sure the service files are imported in `main.dart`
5. **Check enum/primitive types** — never `context.watch<ThemeMode>()` (enum) or `context.watch<String>()`; wrap them in `ValueNotifier<>` or `ChangeNotifier`
6. **Build and test** — `flutter build web --release`, deploy build output to web root
