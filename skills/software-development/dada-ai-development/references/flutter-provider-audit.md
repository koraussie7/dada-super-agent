# Provider Audit (2026-05-28 Update)

## 9 Missing Providers Found During Flutter Web CanvasKit Blank Screen Debug

When the Flutter web app rendered blank, the root cause was threefold — one was missing Provider registrations. The following services were missing from `main.dart` `MultiProvider`:

### Missing Providers
- `SpeechService` — AI voice input
- `CommerceService` — E-commerce features
- `WalletService` — DADA wallet/points
- `HotelService` — Hotel auction
- `GroupChatService` — Group messaging
- `LoopsService` — Video feed/Loops
- `BlockchainService` — Minima blockchain
- `VoiceService` — Voice chat
- `OnlyFansService` — Subscription content

### Fix Pattern
```dart
// In main.dart, add to the MultiProvider list:
ChangeNotifierProvider(create: (_) => SpeechService()),
ChangeNotifierProvider(create: (_) => CommerceService()),
// ...etc
```

### Provider Audit Checklist
When debugging blank Flutter web screens:
1. Check browser console for `ProviderNotFoundException` or `Error: Could not find the correct Provider`
2. Open `lib/main.dart` and count registered providers vs imported service files
3. `grep -rn "extends ChangeNotifier" lib/services/ | wc -l` vs provider count
4. Any service used in a Screen's `build()` or `initState()` must be registered at the app root
