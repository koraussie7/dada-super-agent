# Hotel Booking (P2P Reverse Auction) — Live 2026-05-17

## Overview
Reverse auction hotel booking — guests post a request with dates, location, and budget; hotels bid against each other; guest selects the best bid.

## Architecture

```
Flutter App (privseai.com)
  └── HotelService (hotel_service.dart)
        └── HTTP → muhantube.com/hotel/* 
              └── Caddy (@apiRoutes named matcher)
                    └── localhost:8000
                          └── DADA-AI server (app.main:app)
                                └── router: app/routers/hotel_booking.py
                                      └── persistence: hotel_bookings.json
```

The hotel API lives in the **DADA-AI server** (`/root/DADA-AI/server/app/routers/hotel_booking.py`), NOT in liberty-web/server.py. Uses JSON file persistence (`hotel_bookings.json`).

## API Endpoints

| Method | Endpoint | Request Body | Response |
|--------|----------|-------------|----------|
| POST | `/hotel/request` | `{check_in, check_out, guests, location, max_budget?, requirements?}` | `{request_id, status: "bidding"}` |
| POST | `/hotel/bid/{request_id}` | `{hotel_id, hotel_name, price, message, amenities?, rating?}` | `{status: "bid_submitted", bid_id}` |
| GET | `/hotel/bids/{request_id}` | — | `{request_id, bids: [...], request: {...}}` |
| POST | `/hotel/select/{request_id}` | `{hotel_id}` | `{status: "confirmed", request_id, hotel_id}` |
| GET | `/hotel/requests` | `?status=bidding` (optional) | `[{request objects}]` (newest first) |
| GET | `/hotel/request/{request_id}` | — | Singular request object |

## Data Model

**Request object:**
```
id (str, e.g. "hr_a1b2c3d4")
status (str: "bidding" | "confirmed")
created_at (ISO datetime)
expires_at (ISO datetime, +5 min auto-expiry)
check_in, check_out (str: "YYYY-MM-DD")
guests (int)
location (str)
max_budget (int, optional)
requirements (list[str])  // e.g. ["pool", "breakfast"]
```

**Bid object:**
```
id (str, e.g. "hb_e5f6g7h8")
hotel_id (str)
hotel_name (str)
price (int, USD)
message (str)
amenities (list[str], optional)
rating (float, 0.0 default)
submitted_at (ISO datetime)
```

## Flutter Implementation

### Files
| File | Path | Purpose |
|------|------|---------|
| hotel_service.dart | `flutter_app/lib/services/hotel_service.dart` | ChangeNotifier with all API methods |
| hotels_screen.dart | `flutter_app/lib/screens/hotels_screen.dart` | Main tab: list of all requests + create button |
| hotel_request_screen.dart | `flutter_app/lib/screens/hotel_request_screen.dart` | Form: check-in/out, guests, location, budget |
| hotel_bid_screen.dart | `flutter_app/lib/screens/hotel_bid_screen.dart` | Bid board: real-time polling, accept, place bid |

### Bottom Nav Integration
The Hotels tab is the **6th tab** (index 4) in `MainBottomNav`, positioned between Commerce (index 3) and Settings (index 5). Uses `Icons.hotel_outlined` / `Icons.hotel`.

### Key Service Methods
- `createRequest(...)` → POST /hotel/request, returns request_id
- `fetchAllRequests()` → GET /hotel/requests
- `fetchRequestDetail(requestId)` → GET /hotel/bids/{id} (includes bids + request)
- `submitBid(requestId, hotelId, hotelName, price, message)` → POST /hotel/bid/{id}
- `selectBid(requestId, hotelId)` → POST /hotel/select/{id}

### Refresh Pattern
Bid screen auto-polls every 10s via `Timer.periodic(Duration(seconds: 10))` for real-time updates. Main list refreshes on pull-to-refresh or navigating back from create screen.

## Caddy Configuration

Hotel endpoints must be proxied through Caddy. The muhantube.com block uses a named matcher:

```caddy
muhantube.com {
    @apiRoutes {
        path /ai/* /health /opencode/* /blockchain/* /leaderboard/* /loops/* /minima/* /ws/* /home/* /couple* /commerce/* /hotel/*
    }
    handle @apiRoutes {
        reverse_proxy localhost:8000
    }
}
```

Adding `/hotel/*` to the `@apiRoutes` path list is required. After modifying:
```bash
caddy reload --config /etc/caddy/Caddyfile
```

## Key Differences from Initial Design

| Aspect | Initial Design | Actual Deployment |
|--------|---------------|-------------------|
| Backend | New liberty-web endpoints | DADA-AI existing `hotel_booking.py` router |
| Persistence | SQLite | JSON file (`hotel_bookings.json`) |
| Currency | KRW (won) | USD |
| Requirements | Checkbox list (WiFi, Pool, etc.) | Comma-separated text input |
| Budget UI | Slider (100,000 won default) | Number text field |
| P2P Integration | `P2PService.incoming` stream | HTTP polling (10s timer) |
| Guest tracking | Guest ID/name fields | Anonymous (no guest_id in request) |
| Status values | "open" / "booked" | "bidding" / "confirmed" |
| Select endpoint | By bid_id (`/hotel/select/{bid_id}`) | By request_id + hotel_id (`/hotel/select/{request_id}`) |
| Nav position | Could be separate route | 6th tab in MainBottomNav |

## Pitfalls
- Adding new API endpoints requires BOTH a server router AND a Caddy config update. The Caddyfile has TWO sites that proxy to localhost:8000 — privseai.com uses individual `handle` blocks, while muhantube.com uses an `@apiRoutes` named matcher. Know which domain your Flutter app talks to.
- After restarting the DADA-AI server via `uvicorn` CLI directly (not PM2), port 8000 may remain occupied if PM2 or another process auto-restarts. Kill the old process first: `kill $(lsof -ti:8000)`.
- If the Flutter app shows the Hotels tab but API calls fail (empty lists), verify Caddy proxy: `curl -sk https://muhantube.com/hotel/requests` should return `[]` or data, not 404.
