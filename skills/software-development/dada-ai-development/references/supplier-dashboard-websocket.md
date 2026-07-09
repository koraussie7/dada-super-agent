# Supplier Dashboard WebSocket Integration

> Pattern used to connect hotel/food/massage booking services to the supplier dashboard in real-time.

## Architecture

```
Customer Request (POST /hotel/request, /food/request, /massage/request)
  → Service DB (JSON file)  ✅ existing
  → supplier_integration.sync_to_supplier()  ✅ NEW
     → supplier_orders (SQLite) — central dashboard DB
     → supplier_connections WebSocket broadcast → supplier dashboards
```

## Key Components

### 1. Shared Integration Module
**File**: `server/app/routers/supplier_integration.py`

```python
async def sync_to_supplier(
    service_type: str,
    items: dict = None,
    total_amount: float = 0,
    note: str = "",
) -> dict:
    # 1) INSERT into supplier_orders (SQLite)
    # 2) broadcast_supplier_event("new_order", ...) via WebSocket
```

### 2. Per-Service Patches
Each booking endpoint (`hotel_booking.py`, `food_delivery.py`, `massage_booking.py`) calls `sync_to_supplier()` after saving to its own JSON DB.

```python
try:
    from app.routers.supplier_integration import sync_to_supplier
    await sync_to_supplier(
        service_type="hotel",
        items={"check_in": req.check_in, "location": req.location, ...},
        total_amount=float(req.max_budget or 0),
    )
except Exception as e:
    logger.warning(f"Supplier sync failed: {e}")
```

### 3. WebSocket Events
| Event | Trigger | Payload |
|-------|---------|---------|
| `new_order` | New hotel/food/massage request | `{order: {...}, source: "hotel"}` |
| `order_status_changed` | Supplier confirms/completes | `{order: {...}}` |

### 4. Existing Infrastructure (already in place)
- `main.py`: `/ws` WebSocket endpoint, `supplier_connections` dict
- `supplier_dashboard.py`: `broadcast_supplier_event()` helper
- `supplier_dashboard.py`: `supplier_orders` SQLite table with stats/orders endpoints

### 5. Bug Found
`massage_booking.py` line 75: `from app.main import food_connections` — massage events incorrectly use `food_connections` instead of `supplier_connections`. Low impact (no active food WS clients), but should fix when touching massage features.
