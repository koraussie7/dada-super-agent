# Supplier Dashboard + Riverpod Integration

## Overview

The Supplier Dashboard lets hotel/massage/food/taxi providers view and manage customer orders in real-time. Uses Riverpod for state management, FastAPI for backend, and Caddy for routing.

## Architecture

```
Flutter Web (ConsumerWidget + Riverpod)
    │
    ├── ref.watch(supplierStatsProvider)      → GET /supplier/stats
    ├── ref.watch(supplierOrdersProvider(params)) → GET /supplier/orders?status=&service_type=
    └── _updateOrderStatus()                   → POST /supplier/order/status
                        │
                        ▼
              DADA-AI FastAPI (localhost:8000)
              /root/DADA-AI/server/app/routers/supplier_dashboard.py
                        │
                        ▼
                  supplier.db (SQLite, /root/liberty-web/supplier.db)
```

## Server-Side (FastAPI Router)

**Location:** `/root/DADA-AI/server/app/routers/supplier_dashboard.py`

**Endpoints:**

| Method | Path | Purpose |
|--------|------|---------|
| GET | /supplier/stats | Summary stats (total/pending/confirmed/completed/revenue/today) |
| GET | /supplier/orders | Filtered order list (query params: status, service_type) |
| POST | /supplier/order | Create new order |
| POST | /supplier/order/status | Update order status (pending→confirmed→preparing→completed) |
| GET | /supplier/service-types | Available service categories |

**Registration in main.py:**
```python
from app.routers.supplier_dashboard import router as supplier_router
app.include_router(supplier_router)
```

**DB Schema:**
```sql
CREATE TABLE supplier_orders (
    id TEXT PRIMARY KEY, supplier_id TEXT DEFAULT '',
    service_type TEXT NOT NULL,        -- 'hotel' | 'food' | 'massage' | 'taxi'
    customer_name TEXT NOT NULL DEFAULT '',
    customer_phone TEXT DEFAULT '',
    items TEXT DEFAULT '{}',           -- JSON string of item details
    total_amount REAL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'pending',  -- pending | confirmed | preparing | completed | cancelled
    note TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now')),
    confirmed_at TEXT, completed_at TEXT
);
```

## Flutter-Side (Riverpod 2.x)

### Version
Use `flutter_riverpod: ^2.6.1` — version 3.x conflicts with `freezed` and `web_socket_channel`.

### Coexistence with `provider` package
```dart
// main.dart — hide ChangeNotifierProvider to avoid ambiguous-import errors
import 'package:flutter_riverpod/flutter_riverpod.dart' hide ChangeNotifierProvider;
import 'package:provider/provider.dart';
```

### Provider Definitions (lib/providers/dashboard_providers.dart)

**Simple State (tab filter):**
```dart
final serviceFilterProvider = StateProvider<String>((ref) => 'all');
```

**Async Stats:**
```dart
final supplierStatsProvider = FutureProvider<SupplierStats>((ref) async {
  final client = ref.watch(httpClientProvider);
  final response = await client.get(Uri.parse('$baseUrl/supplier/stats'));
  // ... parse and return SupplierStats
});
```

**Parameterized Orders (Family pattern):**
```dart
class OrderFilterParams {
  final String status;
  final String serviceType;
  const OrderFilterParams({this.status = '', this.serviceType = ''});
}

final supplierOrdersProvider = FutureProvider.family<List<SupplierOrder>, OrderFilterParams>(
  (ref, params) async {
    // ... fetch with query params
  },
);
```

**Mutation (direct HTTP + invalidate):**
```dart
Future<void> _updateOrderStatus(WidgetRef ref, String orderId, String newStatus) async {
  final client = ref.read(httpClientProvider);
  await client.post(Uri.parse('$baseUrl/supplier/order/status'), ...);
  ref.invalidate(supplierStatsProvider);
  ref.invalidate(supplierOrdersProvider(const OrderFilterParams()));
}
```

### UI Pattern (ConsumerWidget + AsyncValue.when)
```dart
class SupplierDashboardScreen extends ConsumerWidget {
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final statsAsync = ref.watch(supplierStatsProvider);
    final filter = ref.watch(serviceFilterProvider);
    final ordersAsync = ref.watch(supplierOrdersProvider(OrderFilterParams(serviceType: filter)));

    return Scaffold(
      body: Column(children: [
        statsAsync.when(
          data: (stats) => _StatsCards(stats: stats),
          loading: () => const _ShimmerStats(),
          error: (_, __) => const SizedBox.shrink(),
        ),
        // Service tabs...
        Expanded(child: ordersAsync.when(
          data: (orders) => ListView(...),
          loading: () => const Center(child: CircularProgressIndicator()),
          error: (err, _) => Text('Error: $err'),
        )),
      ]),
    );
  }
}
```

### Screen States Handled
- **Loading**: Shimmer cards for stats, spinner for order list
- **Empty**: "주문이 없습니다" with inbox icon
- **Error**: Error text with retry via Pull-to-Refresh
- **Data**: Stats cards + order list with action buttons
- **Refresh**: Pull-to-Refresh invalidates all providers

## Caddy Route Registration
```caddy
handle /supplier/* {
    reverse_proxy localhost:8000
}
```
⚠️ Caddy 2.11 requires multi-line block format. Inline `handle /x { reverse_proxy ... }` causes parse error.

## Pitfalls

1. **Wrong server.py**: The running server on port 8000 is `/root/DADA-AI/server/` (FastAPI with uvicorn). `/root/liberty-web/server.py` is a **different server** that is NOT running in production. Always modify the DADA-AI server router files, not liberty-web.
2. **Riverpod version**: Don't use 3.x. Stick to `^2.6.1` — it supports all needed patterns (FutureProvider, Family, StateProvider, ConsumerWidget).
3. **Ambiguous import**: Always hide ChangeNotifierProvider from flutter_riverpod when using both packages.
4. **Mutation pattern**: Use direct HTTP calls + ref.invalidate(), NOT FutureProvider.family for mutations.
5. **Caddy parse errors**: Multi-line format required for handle blocks in Caddy 2.11.
