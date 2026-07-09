# Phase 1: Routes + Provider 연결

## main.dart 변경사항

### Provider 등록
```dart
ChangeNotifierProvider(create: (_) {
  final svc = FoodDeliveryService();
  svc.loadMenu();  // menu 미리 로드
  return svc;
}),
```

### Named Routes (param-free screens only)
```dart
'/food/request': (_) => const FoodRequestScreen(),
```

⚠️ `FoodBidScreen(required requestId)`, `FoodConfirmScreen(required restaurantName, price, estimatedMinutes)` — Use `Navigator.push` not named routes.

### Imports
```dart
import 'services/food_delivery_service.dart';
import 'screens/food_request_screen.dart';
import 'screens/food_bid_screen.dart';
import 'screens/food_confirm_screen.dart';
```

## home_screen.dart — Food Delivery Card

Add after `_SparkMatchCard()` in the home screen body:
```dart
_FoodDeliveryCard(),
const SizedBox(height: 8),
```

Widget class (paste at bottom of file, before `_PlaceholderThumb`):
- Uses `Icons.delivery_dining`
- Gradient: `Color(0xFF6366F1)` → `Color(0xFFA855F7)`
- Text: "Food Delivery 🍔" / "Name your price · Restaurants bid · Save money!"
- Navigation: `Navigator.pushNamed(context, '/food/request')`

## Pitfalls
- `context.read<Service>()` in `initState` must be wrapped in `addPostFrameCallback`
- `lastAddress` getter alias needed: `String get lastAddress => _deliveryAddress;`
- Provider `create:` is a callback, not an invocation — no trailing `()`
