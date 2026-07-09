# Food Delivery (InDriver-Style Auction) Integration

Added during session 2026-05-17. Full-stack feature: Flutter frontend + FastAPI backend + JSON persistence.

## Architecture

```
HomeScreen → [FoodDeliveryCard]
    → FoodRequestScreen (menu + cart + address + budget)
        → POST /food/request (API)
            → FoodBidScreen (poll bids every 5s)
                → POST /food/select/{id} (API)
                    → FoodConfirmScreen (animation + confirmation)
```

## Flutter Side

### Files
- `services/food_delivery_service.dart` (661 lines) — MenuItem, FoodBid, cart CRUD, bidding lifecycle, countdown
- `screens/food_request_screen.dart` (980 lines) — Category chips, menu grid, cart, address input, budget slider
- `screens/food_bid_screen.dart` (708 lines) — Bid list, Hermes AI recommendation, accept/cancel
- `screens/food_confirm_screen.dart` (419 lines) — Success animation, order status

### Key Integration Points
1. **main.dart**: Provider registration + route for `/food/request` (only param-free route)
2. **home_screen.dart**: `_FoodDeliveryCard` widget with gradient + delivery icon
3. **Internal navigation**: `Navigator.push(MaterialPageRoute(...))` with params — NOT named routes (screens have required constructor params)

### Pitfalls
- `FoodBidScreen` requires `requestId`, `FoodConfirmScreen` requires `restaurantName`, `price`, `estimatedMinutes` — these can't be in named routes
- The `lastAddress` getter was missing from `FoodDeliveryService` — add as `String get lastAddress => _deliveryAddress;`

## Backend (FastAPI)

### Router: `server/app/routers/food_delivery.py`
- `POST /food/request` → creates order, returns `request_id`
- `POST /food/bid/{request_id}` → restaurant submits bid
- `GET /food/bids/{request_id}` → list all bids for an order
- `POST /food/select/{request_id}` → customer selects winning bid

### Registration
The router was already written but NOT registered in `main.py`. Must add:
```python
from app.routers.food_delivery import router as food_delivery_router
app.include_router(food_delivery_router)
```

### Field Compatibility
Flutter sends `{"restaurant_id": bidId}` to `/food/select/{id}` but the Pydantic model stores bids with `id`. The select handler must accept both `bid_id` and `restaurant_id`.

### Persistence
Uses `food_orders.json` (simple JSON file, not DB). Contains `{requests: {}, bids: {}}`.

## Deployment
```bash
cd /root/DADA-AI/flutter_app && flutter build web --release
# Copy build/web/ → /var/www/privseai/build/web/
# Restart Caddy
```
