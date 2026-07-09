# Flutter Provider Patterns for DADA-AI

## Blank Screen on Provider-Dependent Screens

**Symptom:** A screen shows empty/blank content with no error, or a `ProviderNotFoundException` in debug mode.

**Root Cause:** The screen's `context.watch<T>()` call references a Provider type `T` that was never registered in the widget tree's `MultiProvider` ancestor.

**Diagnosis:** 
1. Find all `context.watch<T>()` and `context.read<T>()` calls in the problematic screen
2. Check each type `T` against the `MultiProvider` in `main.dart`
3. Missing types → cause of blank screen

**Fix Template:**

```dart
return MultiProvider(
  providers: [
    ChangeNotifierProvider(create: (_) => P2PService()),
    ChangeNotifierProvider(create: (_) => ChatService()),
    // Any service with constructor deps:
    ChangeNotifierProvider(create: (ctx) => LibertyBridge(
      ctx.read<P2PService>(),
      ctx.read<ChatService>(),
    )),
    // ValueNotifier as ChangeNotifierProvider:
    ChangeNotifierProvider(create: (_) => ValueNotifier<ThemeMode>(ThemeMode.dark)),
  ],
  child: Consumer<ValueNotifier<ThemeMode>>(
    builder: (context, tn, _) => MaterialApp(
      theme: _buildLightTheme(),
      darkTheme: _buildDarkTheme(),
      themeMode: tn.value,
      home: const MainScreen(),
    ),
  ),
);
```

## Theme Toggle with ValueNotifier

For a working dark/light theme switch:

1. Register `ValueNotifier<ThemeMode>` in `MultiProvider`
2. Wrap `MaterialApp` with `Consumer<ValueNotifier<ThemeMode>>`
3. Provide both `theme` and `darkTheme` + `themeMode`
4. In settings screen: `context.watch<ValueNotifier<ThemeMode>>().value`

**Pitfall:** Do NOT use `context.watch<ThemeMode>()` — ThemeMode is an enum, not a ChangeNotifier. Use `ValueNotifier<ThemeMode>` instead.

## Service Constructor Dependencies

When a service (ChangeNotifier) depends on another service, use `ctx.read<T>()` in the provider's `create` callback:

```dart
ChangeNotifierProvider(create: (ctx) => MyService(
  ctx.read<P2PService>(),
  ctx.read<ChatService>(),
))
```

This pattern ensures dependencies are resolved from the provider tree above the current provider, without circular dependency issues.

## Common Provider Types in DADA-AI

| Provider Type | Purpose | Dependencies |
|---------------|---------|-------------|
| `P2PService` | WebSocket P2P messaging | None |
| `ChatService` | Chat message history | None |
| `LibertyBridge` | Bridges P2P + Chat + AI | P2PService, ChatService |
| `ValueNotifier<ThemeMode>` | Theme toggle state | None |
| `WalletService` | Minima blockchain wallet | None (singleton via factory) |
| `DatingService` | Dating/matching | None |
| `FoodDeliveryService` | Food ordering | None |
| `TaxiService` | Taxi booking | None |
| `MassageService` | Massage booking | None |
| `LocationService` | Geolocation | None |
