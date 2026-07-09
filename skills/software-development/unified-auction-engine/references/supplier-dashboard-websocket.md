# Supplier Dashboard WebSocket Real-time Architecture

## Overview

When a customer places an order (or a supplier updates an order status), the server broadcasts a WebSocket message to all connected supplier dashboard clients. The Flutter dashboard auto-refreshes by invalidating its Riverpod providers.

## Flow

```
Customer orders → POST /supplier/order
                       │
                       ▼
              Save to SQLite (supplier.db)
                       │
                       ▼
              broadcast_supplier_event("new_order", {order: ...})
                       │
                       ▼
              WebSocket /ws → all supplier_connections clients
                       │
                       ▼
              Flutter supplierRealtimeProvider receives event
                       │
                       ▼
              ref.invalidate(supplierStatsProvider)
              ref.invalidate(supplierOrdersProvider)
                       │
                       ▼
              UI auto-refreshes with new data
```

## Server Implementation

### 1. Add supplier_connections to main.py

```python
# /root/DADA-AI/server/app/main.py
supplier_connections: dict[str, WebSocket] = {}
```

### 2. Register WS handler

```python
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    client_id = str(id(websocket))
    connections[client_id] = websocket
    try:
        while True:
            data = await websocket.receive_text()
            msg = json_mod.loads(data)
            msg_type = msg.get("type", "")
            if msg_type == "supplier_register":
                supplier_connections[client_id] = websocket
                await websocket.send_text(json_mod.dumps({
                    "type": "supplier_registered", "client_id": client_id
                }))
    finally:
        connections.pop(client_id, None)
        hotel_connections.pop(client_id, None)
        supplier_connections.pop(client_id, None)
```

### 3. Broadcast helper in supplier_dashboard.py

```python
async def broadcast_supplier_event(event_type: str, data: dict):
    from app.main import supplier_connections
    import json as json_mod
    payload = json_mod.dumps({"type": event_type, **data})
    dead = []
    for cid, ws in supplier_connections.copy().items():
        try:
            await ws.send_text(payload)
        except Exception:
            dead.append(cid)
    for cid in dead:
        supplier_connections.pop(cid, None)
```

### 4. Call after mutation

```python
@router.post("/supplier/order")
async def create_supplier_order(order: SupplierOrderCreate):
    ...  # save to DB
    await broadcast_supplier_event("new_order", {"order": result})
    return result

@router.post("/supplier/order/status")
async def update_order_status(update: SupplierStatusUpdate):
    ...  # update DB
    await broadcast_supplier_event("order_status_changed", {"order": result})
    return result
```

## Flutter Implementation

### Provider (`lib/providers/dashboard_providers.dart`)

```dart
final supplierRealtimeProvider = Provider<void>((ref) {
  final baseUrl = AppConstants.apiBaseUrl;
  final wsUrl = baseUrl.replaceFirst('http://', 'ws://')
                        .replaceFirst('https://', 'wss://');
  late WebSocketChannel channel;

  void connect() {
    try {
      channel = WebSocketChannel.connect(Uri.parse('$wsUrl/ws'));
      channel.sink.add(jsonEncode({'type': 'supplier_register'}));

      channel.stream.listen((data) {
        try {
          final msg = jsonDecode(data as String) as Map<String, dynamic>;
          final type = msg['type'] as String?;
          if (type == 'new_order' || type == 'order_status_changed') {
            ref.invalidate(supplierStatsProvider);
            ref.invalidate(supplierOrdersProvider(const OrderFilterParams()));
          }
        } catch (e) {
          debugPrint('[Dashboard] WS parse error: $e');
        }
      }, onError: (_) {
        Future.delayed(const Duration(seconds: 5), connect);
      }, onDone: () {
        Future.delayed(const Duration(seconds: 5), connect);
      });
    } catch (e) {
      debugPrint('[Dashboard] WS connect error: $e');
      Future.delayed(const Duration(seconds: 5), connect);
    }
  }

  connect();

  ref.onDispose(() {
    try { channel.sink.close(); } catch (_) {}
  });
});
```

### Activation in Screen

```dart
// In ConsumerWidget.build():
ref.watch(supplierRealtimeProvider);  // Just watching activates the listener
```

## Events

| Event Type | Trigger | Payload |
|-----------|---------|---------|
| `new_order` | POST /supplier/order | `{order: {...}}` |
| `order_status_changed` | POST /supplier/order/status | `{order: {...}}` |

## File Locations

- Server router: `/root/DADA-AI/server/app/routers/supplier_dashboard.py`
- Server main: `/root/DADA-AI/server/app/main.py`
- Flutter providers: `lib/providers/dashboard_providers.dart`
- Flutter screen: `lib/screens/supplier_dashboard_screen.dart`
