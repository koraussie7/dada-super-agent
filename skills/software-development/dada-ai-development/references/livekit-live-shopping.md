# LiveKit Live Shopping System

## Overview
TikTok Live Shopping 스타일 시스템 — 실시간 영상(LiveKit) + 드랍쉬핑 상품 + 결제 통합.

## Architecture

```
Flutter App ──HTTP──→ FastAPI (live_shopping.py)
  │                      │
  │                      ├── live_sessions.json (세션 데이터)
  │                      └── /dropship/products API (상품 정보)
  │
  └── LiveKit SDK ──WebRTC──→ LiveKit Server (SFU)
```

## Backend API (`app/routers/live_shopping.py`)

### Endpoints

| Method | Route | Description |
|--------|-------|-------------|
| POST | `/live/start` | 호스트 방송 시작 + 상품 연결 |
| POST | `/live/{id}/join` | 시청자 입장 |
| POST | `/live/{id}/end` | 방송 종료 |
| GET | `/live/active` | 진행중인 방송 목록 |
| GET | `/live/{id}` | 세션 상세 |
| GET | `/live/health` | LiveKit 설정 상태 |

### Live Session Model
```python
{
  "session_id": "live_38ede40a",
  "host_name": "Danang",
  "title": "🔥 무선 이어폰 라이브 할인!",
  "status": "live",  # "live" | "ended"
  "product_ids": [1001],
  "viewer_count": 0,
  "livekit_room": "room_307d6108",
  "created_at": "...",
  "products": [{ "id": 1001, "name": "무선 이어폰", "price": 29900 }]
}
```

### Registration in main.py
```python
from app.routers.live_shopping import router as live_shopping_router
app.include_router(live_shopping_router)
```
⚠️ Route order matters — `/live/health` must be registered BEFORE `/live/{session_id}` to avoid "health" being matched as a session_id.

### LiveKit Token (JWT)
```python
import jwt
claims = {
  "iss": LIVEKIT_API_KEY,
  "sub": identity,
  "exp": now + 3600,
  "video": {
    "room": room_name,
    "roomJoin": True,
    "canPublish": is_host,  # host=True, viewer=False
    "canSubscribe": True,
  }
}
token = jwt.encode(claims, LIVEKIT_API_SECRET, algorithm="HS256")
```
If no LiveKit credentials configured, returns room name as token (tokenless mode for development).

## Flutter Implementation

### Files

| File | Role |
|------|------|
| `services/live_shopping_service.dart` | LiveShoppingService (ChangeNotifier) — fetchActiveSessions, startLiveSession, joinSession, endLiveSession |
| `screens/live_commerce_screen.dart` | Combined screen: LiveShoppingScreen (tabbed: LIVE / 내 방송) + GoLiveSheet + LiveBroadcastScreen + LiveViewerScreen |

### Provider Registration (main.dart)
```dart
import 'services/live_shopping_service.dart';
// In MultiProvider:
ChangeNotifierProvider(create: (_) => LiveShoppingService()),
```

### Bottom Nav Integration
```dart
// In _allItems (bottom_nav.dart):
_NavItem(Icons.live_tv, '라이브쇼핑'),

// In _screens:
LiveShoppingScreen(),
```
New item inserted between `드랍쉬핑` and `Loops` in the second nav row.

### Key Flows

**Host (Go Live):**
1. Host taps "Go Live" → `_GoLiveSheet` opens
2. Fills title, description (product auto-connected: ID 1001)
3. `POST /live/start` → returns `livekit_room` + `livekit_token`
4. `_LiveBroadcastScreen` opens → shows LiveKit video placeholder
5. Tap "방송 종료하기" → `POST /live/{id}/end`

**Viewer:**
1. Views active streams list → taps a card
2. `_LiveViewerScreen` opens → LiveKit video + product carousel
3. Can scroll through products horizontally
4. "구매하기" button → triggers purchase flow

### LiveKit Integration (Future)
When LiveKit server is ready:
1. Add `livekit_client` to pubspec.yaml
2. Replace `Container(color: ..., child: placeholder)` with `LiveKitVideoWidget` in both `_LiveBroadcastScreen` and `_LiveViewerScreen`
3. Use the room name + token from API response to connect:
```dart
import 'package:livekit_client/livekit_client.dart';
final room = Room();
await room.connect(wsUrl, token);
// For host:
await room.localParticipant?.setCameraEnabled(true);
// For viewer:
final tracks = room.remoteParticipants.values
    .map((p) => p.videoTracks)
    .expand((t) => t)
    .toList();
```

## LiveKit Server Setup

### Option 1: LiveKit Cloud (Free Tier)
1. Sign up at https://cloud.livekit.io
2. Create project → get `LIVEKIT_API_KEY` + `LIVEKIT_API_SECRET`
3. Add to server `.env`:
```
LIVEKIT_API_KEY=API...
LIVEKIT_API_SECRET=...
LIVEKIT_HOST=https://my-project.livekit.cloud
```

### Option 2: Docker Self-hosted (실제 운영중)

**위치:** `/opt/livekit/`

```yaml
# docker-compose.yml (버전 속성 불필요, 제거할 것)
services:
  livekit:
    image: livekit/livekit-server:latest
    container_name: livekit-server
    restart: unless-stopped
    ports:
      - "7880:7880/tcp"   # HTTP + WebSocket
      - "7881:7881/udp"   # WebRTC UDP media
      - "7882:7882/udp"   # WebRTC UDP media
    volumes:
      - ./livekit.yaml:/etc/livekit/livekit.yaml:ro
      - ./data:/var/lib/livekit
    command: --config /etc/livekit/livekit.yaml
```

```yaml
# livekit.yaml — 주의: codec mime 형식 필수!
port: 7880
rtc:
  udp_port: 7881
  tcp_port: 7882
  use_external_ip: true
keys:
  DADAAIKey: DADAAISecret2026
logging:
  level: info
room:
  auto_create: true
  enabled_codecs:
    - mime: video/VP8      # ✅ "video/VP8" 문자열 아님. mime: 키 필요
    - mime: video/H264     # ✅
    - mime: audio/opus     # ✅
```

**DNS/STUN 주의:** `stun:stun.l.google.com:19302` 형식은 Go STUN resolver에서 `too many colons` 오류 발생. 최신 LiveKit은 내장 STUN 사용하므로 별도 설정 불필요.

```bash
# 실행
cd /opt/livekit && docker compose up -d

# 확인
curl -s http://localhost:7880  # → "OK"

# 로그
docker logs livekit-server
```

**.env 설정 (server/.env):**
```bash
LIVEKIT_API_KEY=DADAAIKey
LIVEKIT_API_SECRET=DADAAISecret2026
LIVEKIT_HOST=http://localhost:7880
```

**PM2 환경변수 로드:** `pm2 restart dada-ai-server --update-env` 필수 (env 파일만 바꾸면 적용 안 됨)

## Testing with curl
```bash
# Start a live session
curl -s -X POST http://localhost:8000/live/start \
  -H "Content-Type: application/json" \
  -d '{"host_name":"Danang","title":"🔥 Live!","product_ids":[1001]}'

# List active
curl -s http://localhost:8000/live/active

# Join
curl -s -X POST http://localhost:8000/live/{session_id}/join \
  -H "Content-Type: application/json" \
  -d '{"viewer_name":"TestUser"}'

# End
curl -s -X POST http://localhost:8000/live/{session_id}/end
```

## Pitfalls
1. **Route ordering**: `GET /live/health` must be declared BEFORE `GET /live/{session_id}` in FastAPI. Otherwise "health" gets matched as a session_id parameter.
2. **Dropship data is in-memory**: The dropship product store is in-memory (not persisted). On server restart, products must be re-created before `/live/start` can attach them.
3. **LiveKit token generation requires `PyJWT`**: Install via `pip install pyjwt`. Falls back to room-name-only if not installed.
4. **LiveKit not required for UI**: The Flutter screens show placeholder UI without LiveKit. Only actual video streaming needs it.
