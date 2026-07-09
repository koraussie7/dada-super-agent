# Service Integration Module — Auto-Sync to Supplier Dashboard

> Created: 2026-05-18 | File: `app/routers/supplier_integration.py`

## Problem

Each service (hotel, food, massage) stores requests in its own JSON file database. The supplier dashboard needs a unified view in its SQLite `supplier_orders` table, updated in real-time.

## Solution

A shared `supplier_integration.py` module that each service endpoint calls after creating a request. It:

1. Inserts a row into `supplier_orders` (SQLite)
2. Broadcasts a `new_order` event via WebSocket to all connected supplier dashboard clients

## Architecture

```
hotel_booking.py ──┐
food_delivery.py ──┼──→ supplier_integration.sync_to_supplier() ──→ supplier_orders (SQLite)
massage_booking.py ┘                                                   │
                                                                        ├→ broadcast_supplier_event("new_order")
                                                                        │      └→ supplier_connections WebSocket
                                                                        └→ returns created order dict
```

## Implementation

### Core Module (`app/routers/supplier_integration.py`)

```python
import json, logging, sqlite3, uuid
from datetime import datetime

SUPPLIER_DB = "/root/liberty-web/supplier.db"

async def sync_to_supplier(service_type, customer_name="", customer_phone="",
                           items=None, total_amount=0.0, note="", supplier_id=""):
    oid = f"syn_{uuid.uuid4().hex[:12]}"
    now = datetime.utcnow().isoformat()
    items_json = json.dumps(items or {}, ensure_ascii=False)

    conn = sqlite3.connect(SUPPLIER_DB)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """INSERT INTO supplier_orders
           (id, supplier_id, service_type, customer_name, customer_phone,
            items, total_amount, status, note, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)""",
        (oid, supplier_id, service_type, customer_name, customer_phone,
         items_json, total_amount, note, now)
    )
    conn.commit()
    row = conn.execute("SELECT * FROM supplier_orders WHERE id=?", (oid,)).fetchone()
    conn.close()

    if row:
        result = dict(row)
        await _broadcast_supplier_event("new_order", {"order": result, "source": service_type})
        return result
    return {}
```

### Integration Pattern (in each service endpoint)

```python
@router.post("/hotel/request")
async def create_hotel_request(req: HotelRequestIn):
    # ... existing request creation logic ...

    # ── Sync to supplier dashboard ──────────────────────────────────
    try:
        from app.routers.supplier_integration import sync_to_supplier
        await sync_to_supplier(
            service_type="hotel",
            items={
                "check_in": req.check_in,
                "check_out": req.check_out,
                "guests": req.guests,
                "location": req.location,
                "requirements": req.requirements,
                "max_budget": req.max_budget,
            },
            total_amount=float(req.max_budget or 0),
            note=f"호텔 요청: {req.location}, {req.guests}명",
        )
    except Exception as e:
        logger.warning(f"Supplier sync failed: {e}")
```

## Design Rules

### 1. try/except wrapper
The integration must **never** break the customer's main request. If the supplier sync fails (DB locked, SQLite error), the customer's request still succeeds.

### 2. Lazy import
Import `sync_to_supplier` inside the endpoint function, not at the top of the file. This avoids:
- Circular imports (both files import from each other)
- Import-time errors when the supplier DB is missing
- Startup performance impact

### 3. Service-specific data mapping
Each service maps its domain fields to the `supplier_orders` schema:

| Field | Hotel | Food | Massage |
|-------|-------|------|---------|
| `service_type` | `"hotel"` | `"food"` | `"massage"` |
| `items` | check_in, check_out, guests, location, requirements, max_budget | order_items, delivery_address, max_budget, notes | address, service_type, duration_minutes, max_budget, notes |
| `total_amount` | `max_budget` | `max_budget` | `max_budget` |
| `note` | 호텔 요청: {location}, {guests}명 | 배달 요청: {address}[:50] | 마사지 요청: {service_type}, {duration_minutes}분 |

### 4. Order ID prefix
Use `syn_` prefix for auto-synced orders so they can be distinguished from manually created ones.

## Pitfalls

### ❌ Host file path hardcoded
`SUPPLIER_DB = "/root/liberty-web/supplier.db"` is hardcoded. If the supplier DB moves, update this path. Consider using `os.getenv("SUPPLIER_DB", ...)` like the dashboard does.

### ❌ No deduplication
If the same service endpoint is called multiple times for the same request (e.g., due to retry logic), duplicate `supplier_orders` entries will be created. Each call gets its own `syn_*` ID. Consider adding idempotency if needed.

### ❌ SQLite concurrent writes
SQLite handles concurrent writes with a lock. Under heavy load, the `sync_to_supplier` call may block briefly. The try/except wrapper prevents this from affecting the primary request.

### ❌ WebSocket dead connections
The `_broadcast_supplier_event` function removes dead WebSocket connections on failure. This is handled but can leave stale entries in the `supplier_connections` dict momentarily.

## Current Integrations (as of 2026-05-18)

| Service | Endpoint | File | Status |
|---------|----------|------|--------|
| Hotel | `POST /hotel/request` | `hotel_booking.py:92` | ✅ Active |
| Food | `POST /food/request` | `food_delivery.py:86` | ✅ Active |
| Massage | `POST /massage/request` | `massage_booking.py:82` | ✅ Active |
| Taxi | `POST /taxi/request` | `taxi_booking.py` | 🔲 Not yet |
