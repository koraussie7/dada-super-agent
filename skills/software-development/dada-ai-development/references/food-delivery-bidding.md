# Food Delivery (inDriver-Style Bidding)

## Overview
Customers post a food order request (items, delivery address, max budget) → restaurants bid on it with price + estimated time → customer selects the winning bid. Same reverse-auction pattern as Hotel Booking.

## Architecture
```
Flutter App
  └── FoodDeliveryService (food_delivery_service.dart)
        └── HTTP → localhost:8000/food/*
              └── DADA-AI server router: app/routers/food_delivery.py
                    └── persistence: food_orders.json
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/food/request` | Create order request (items, delivery_address, max_budget, notes) |
| POST | `/food/bid/{request_id}` | Restaurant submits bid (price, estimated_minutes, message, rating) |
| GET | `/food/bids/{request_id}` | List bids for a request |
| POST | `/food/select/{request_id}` | Customer selects winning bid (body: {bid_id}) |

## Flutter Files
| File | Path | Purpose |
|------|------|---------|
| `food_delivery_service.dart` | `flutter_app/lib/services/` | ChangeNotifier with mock menu, cart, createRequest, listenForBids, selectBid |
| `food_request_screen.dart` | `flutter_app/lib/screens/` | Menu grid + cart + address + budget + "Start Bidding" |
| `food_bid_screen.dart` | `flutter_app/lib/screens/` | Live bidding board with countdown timer + AI recommendation |
| `food_confirm_screen.dart` | `flutter_app/lib/screens/` | Order confirmation with restaurant details |

## Key Differences from Hotel Booking

| Aspect | Hotel | Food Delivery |
|--------|-------|---------------|
| Persistence | `hotel_bookings.json` | `food_orders.json` |
| WebSocket channel | `hotel_connections` | `food_connections` |
| ID prefix | `hr_` / `hb_` | `fr_` / `fb_` |
| Currency | int (USD) | float (EUR) |
| Request has | check_in/out, guests, location | items (list), delivery_address, max_budget (float) |
| Bid has | hotel_id, hotel_name, price (int), amenities | restaurant_id, restaurant_name, price (float), estimated_minutes |

## Server Implementation Notes
- Follows exact pattern from `hotel_booking.py` (same JSON persistence, same broadcasting to WebSocket connections)
- `food_connections` dict is imported from `app.main` like `hotel_connections`
- Main.py WebSocket handler needs to add `food_register` type case alongside `hotel_register`
