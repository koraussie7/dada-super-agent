---
name: unified-auction-engine
description: InDriver-style 경매 엔진 — Food/Taxi/Massage/Hotel 통합 설계
---

# 통합 경매 엔진 (Unified Auction Engine) 설계

## 개요
하나의 경매 엔진으로 Food / Taxi / Massage / Hotel 모든 서비스를 커버

## 핵심 아키텍처

### 1. ServiceType Enum
```dart
enum ServiceType { food, taxi, massage, hotel }
```

### 2. 통합 Request 모델
```dart
class AuctionRequest {
  final String id;
  final ServiceType type;
  final String userId;
  final GeoPoint pickup;      // 출발지 (taxi) 또는 서비스 위치
  final GeoPoint? destination; // 도착지 (taxi, food delivery)
  final DateTime? scheduledAt; // 호텔/마사지 예약시간
  final double maxBudget;
  final Map<String, dynamic> meta; // 서비스별 추가 데이터
  final int durationSeconds;       // 경매 시간
  final DateTime createdAt;
}
```

### 3. 통합 Bid 모델
```dart
class AuctionBid {
  final String id;
  final String requestId;
  final String providerId;
  final String providerName;
  final double price;
  final int estimatedMinutes;
  final double rating;
  final String message;
}
```

### 4. 공통 흐름
```
고객:   Request 등록 → 실시간 입찰 실시간 확인 → Bid 수락
제공자: Request 목록 조회 → 가격 제시 (Bid) → 수락 알림
모니터링: Countdown (300s) → 최소가 입찰 자동 추천
```

## 현재 구현 상태

### 🍔 Food Delivery — ✅ 완료
- **Service**: `food_delivery_service.dart` (ChangeNotifier, lat/lng 지원) ✅
- **Screens**: FoodRequest → FoodBid → FoodConfirm (3개 스크린) ✅
- **Routes**: `/food/request` in main.dart ✅
- **Backend**: `routers/food_delivery.py` (JSON persistence + WebSocket broadcast) ✅
- **Location**: Google Maps LocationSearchWidget 교체 완료 + lat/lng 전송 ✅

### 🚗 Taxi — ✅ 완료 (2026-05-17)
- **Service**: `taxi_service.dart` (ChangeNotifier, pickup/dropoff lat/lng) ✅
- **Screens**: TaxiRequest → TaxiBid → TaxiConfirm (3개 스크린) ✅
- **Routes**: `/taxi/request` in main.dart ✅
- **Backend**: `routers/taxi_booking.py` (JSON persistence) ✅
- **Location**: LocationSearchWidget for pickup AND dropoff ✅
- **Home card**: Taxi 카드 (그린-틸 그라디언트) ✅

### 💆 Massage — ✅ 완료 (2026-05-17)
- **Service**: `massage_service.dart` (ChangeNotifier, lat/lng, service type, duration) ✅
- **Screens**: MassageRequest → MassageBid → MassageConfirm (3개 스크린) ✅
- **Features**: 5 service types (Deep Tissue/Swedish/Thai/Sports/Aromatherapy), duration 30-180min, budget $20-$300
- **Location**: LocationSearchWidget for service address ✅
- **Home card**: Massage 💆 카드 (퍼플-핑크 그라디언트) ✅
- **Reference**: `references/massage-implementation.md`

### 🏨 Hotel → Hotel Auctions (2026-05-19 최종 정리)
- ❌ Hotels 탭 **완전 제거** (bottom nav에서 삭제 완료)
- ✅ Hotels 기능을 홈 화면으로 이동 → **"Hotel Auctions 🏨"** 카드
- ✅ 홈화면 `_HotelCard` → `_HotelAuctionsCard` 로 이름 변경 (클래스명 + 표시 타이틀 모두 변경)
- ✅ 타이틀: `Hotel 🏨` → `Hotel Auctions 🏨`
- ✅ 동일한 경로 (`/hotel/request`) 유지, 기능 변함 없음
- ✅ 하단바 Hotels 제거 → **Market** (`Icons.storefront`, `market_screen.dart`) 으로 교체
  - 현재 스크린: `MarketScreen` (`market_screen.dart`) — 사진 촬영 → AI 분석 → P2P 주변 전파

### ✅ Hotel 위치기반 필터링 + 완전 무료 Geocoding 전환 완료 (2026-05-24)

**변경 사항**:
- Google Maps Geocoding API (유료) → **Nominatim (OpenStreetMap)** 완전 무료 전환
- `location.py` — 모든 엔드포인트 Google Maps → Nominatim 교체
  - API 키 제거 완료, User-Agent 헤더만 필요
  - Rate limit: 1 req/s (asyncio.sleep 자동 처리)
- `hotel_booking.py` — 위치기반 기능 대폭 추가:
  - `HotelRequestIn`에 `lat`/`lng` 자동 Geocode (Nominatim)
  - `HotelBidIn`에 `lat`/`lng` 받아서 **Haversine 거리(km)** 자동 계산
  - `GET /hotel/bids/{id}?sort_by=distance|price|rating`
  - `GET /hotel/bids/{id}?max_distance_km=N` — 반경 필터
  - `GET /hotel/nearby?lat=...&lng=...&radius_km=N` — 호텔용 근처검색

| 비교 | Food | Taxi | Hotel (전) | Hotel (후) |
|------|:----:|:----:|:----------:|:----------:|
| lat/lng 전송 | ✅ delivery_lat/lng | ✅ pickup + dropoff | ❌ | ✅ 자동 Geocode |
| 입찰자 위치 | ❌ | ❌ | ❌ | ✅ 호텔 lat/lng |
| 거리 계산 | ❌ | ❌ | ❌ | ✅ Haversine km |
| API 비용 | Google (유료) | Google (유료) | Google (유료) | **Nominatim (무료)** |

**테스트 결과** (역삼동):
- 역삼 아르누보씨티: **0.24km** ✅
- 강남대로 그랜드: **0.98km** ✅
- 선릉 프라임: **1.06km** ✅
- 삼성 코업레지던스: **2.11km** ✅
- 홍대 게스트하우스: **11.95km** (필터에서 제외됨) ✅

## 완성 로드맵
1. ✅ 경매 엔진 일반화 — Food/Taxi 동일 패턴 확인
2. ✅ Food delivery routes 연결 + 백엔드 API
3. ✅ Google Maps 위치검색 통합 (Food + Taxi + Massage + Hotel)
4. ✅ Taxi 구현 완료
5. ✅ Massage/Spa 구현 완료 (5 service types, duration picker)
6. ✅ Hotel LocationSearchWidget 적용 + 홈화면 카드
7. ✅ 모든 서비스 LocationSearchWidget 통합 완료
8. ✅ 공급자 대시보드 + Riverpod 3.0 도입 (2026-05-18)
9. ✅ Hotel 위치기반 필터링 + Nominatim 무료 Geocoding 전환 (2026-05-24)

## Phase 1: Routes + Provider 연결 (레퍼런스: references/phase1-implementation.md)

### main.dart 변경사항
1. **Imports 추가**: `FoodDeliveryService`, 3개 food screen import
2. **Provider 등록**: `ChangeNotifierProvider<FoodDeliveryService>` with `loadMenu()` call
3. **Routes 추가**: `/food/request`, `/food/bids`, `/food/confirm`

### home_screen.dart 변경사항
- `_SparkMatchCard` 패턴 복제 → `_FoodDeliveryCard` 추가
- Navigator.pushNamed('/food/request') 연결
- 보라색 그라디언트 (Color(0xFF6366F1) → Color(0xFFA855F7))

### food_request_screen.dart
- initState에서 loadMenu() 호출 (중복 방지: Provider에서 이미 호출했으면 skip)

참고: `references/phase1-implementation.md`에 Phase 1 구현 코드 예제 있음.

---

## 병렬 구현: FoodPanda Clone (Single-Screen inDrive UI)

DADA-AI 서버의 3-스크린 패턴과 별개로, **FoodPanda Clone 프로젝트** (`/root/FoodPanda-Flutter-Clone-User/`) 에
단일-스크린 inDrive UI 패턴으로 구현된 병렬 버전이 존재합니다.

- Mock data 기반 (no backend)
- `setState()` 단순 상태관리
- 가격 슬라이더 + 제공자 리스트 + 확인 BottomSheet
- 4개 서비스 (식당/마사지/호텔/택시) 동일 패턴

📄 상세: `references/single-screen-indrive-ui-pattern.md`

## 백엔드 API 아키텍처

### FastAPI (DADA-AI/server/app/routers/food_delivery.py)
각 서비스는 독립 라우터 파일로 구성. main.py에 router 등록 필수!

```python
# main.py 등록 패턴
from app.routers.food_delivery import router as food_delivery_router
app.include_router(food_delivery_router)  # BAD: prefix="/api"
```

### API 엔드포인트 패턴 (Food 예시)
| 엔드포인트 | 메서드 | 역할 |
|-----------|:-----:|------|
| `/food/request` | POST | 새 요청 생성 (고객) |
| `/food/bid/{id}` | POST | 입찰 제출 (제공자) |
| `/food/bids/{id}` | GET | 입찰 목록 조회 |
| `/food/select/{id}` | POST | 입찰 수락 (고객) |

### 데이터 저장
- 현재: `food_orders.json` 파일 저장 (간단 프로토타입)
- 추후: MariaDB/PostgreSQL 마이그레이션 필요
- WebSocket: `food_connections` 딕셔너리로 브로드캐스트

### inDriver Clone (참고용)
- GitHub: `mugri-ndeh/indriver_clone` (⭐12, Flutter, Firebase)
- 주요 특징: Firebase Auth + Google Maps + Provider
- 우리와의 차이: Firebase 전용, 오래됨(2022), Web 미지원
- 가져올 것: Google Maps 통합 패턴, 라이더/드라이버 역할분리

### OSS 택시 앱 코드 마이닝 분석 (2026-05-14)
- 10+ 오픈소스 택시/승차공유 프로젝트 소스코드 레벨 분석
- **offfahad/uber-clone** — Flutter 모델/메서드 15+파일 90% 주입 가능
- **Ovikl** — Node.js API 12개 + TCP 소켓 이벤트 80% 주입 가능
- **Taluxi** — Flutter 패키지 + TypeScript 마이크로서비스
- **LibreTaxi** — Go + Telegram Bot (주입 불가, 참고용)
- Firebase → PocketBase, Google Maps → OSM, MongoDB → PocketBase 의존성 매핑 포함
- 📄 **전체 분석**: `references/oss-code-mining-taxi-analysis.md`

## 함정 (Pitfalls)

### Flutter-FastAPI 연결 시
1. **Route prefix 불일치** — Flutter가 `/food/...` 호출하면 서버도 `/food/...`로 등록
2. **Pydantic 필드 기본값** — Flutter에서 안 보내는 필드는 `= ""` 처리
3. **필드명 불일치** — Flutter `restaurant_id` vs Backend `bid_id`: 양쪽 다 받도록 처리
4. **Provider 콜백** — `create: (_) { return svc; }()` ❌ → `create: (_) { return svc; }` ✅

### UI 카드 추가 시
- `_SparkMatchCard` 패턴 복제해서 새로운 서비스 카드 만들기
- `Navigator.pushNamed(context, '/food/request')` 사용
- `Icons.delivery_dining`, `Icons.local_taxi`, `Icons.spa`, `Icons.hotel` 선택

### 위치기반 필터링 (Hotel) — 해결 완료 + 무료 API 전환
- **2026-05-24 해결**: Hotel 모델에 `lat`/`lng` 추가 + Nominatim(무료) Geocode 연동 완료
- Hotel은 `location` 텍스트 입력 시 **Nominatim 자동 Geocode** → lat/lng 저장
- 호텔 입찰 시 `lat`/`lng` 포함하면 요청 위치와의 **거리(km) 자동 계산**
- `GET /hotel/bids/{id}?max_distance_km=3` → 3km 이내 호텔만 필터
- `GET /hotel/nearby?lat=...&lng=...&radius_km=2` → 호텔이 근처 고객 검색

### Google Maps → Nominatim (무료) 전환 시 주의
- **Rate limit**: Nominatim은 1 req/s 제한. 서버 코드에 `asyncio.sleep()` 필수
- **User-Agent 헤더**: Nominatim 정책상 필수. `User-Agent: DADA-AI/1.0` 같은 식별자 포함
- **Autocomplete 정확도**: Google Places보다 떨어짐. 한글 주소는 영문보다 정확도 낮을 수 있음
- **Flutter LocationSearchWidget**: backend `/api/location/search` 호출 방식은 동일하니 UI 변경 불필요
- **Google Maps API 키 제거**: `.env`에서 `GOOGLE_MAPS_API_KEY`는 남겨둬도 무방하지만 `location.py`가 더 이상 참조하지 않음

### 백엔드 API 테스트 시 (curl)
- `POST` 요청 body는 반드시 `-H "Content-Type: application/json"` 헤더 포함
- 반복 참여 테스트는 `for i in $(seq 1 N); do curl -s -X POST ...; done` 패턴 사용
- 모든 입찰 완료 후 `GET /<service>/bids/{request_id}` 로 전체 입찰 현황 확인
- 선택(select) 후 `GET /<service>/request/{request_id}` 로 최종 상태(status=confirmed) 확인

## 서비스 구현 순서 및 패턴

### 공통 구현 패턴 (모든 서비스 동일)

각 서비스는 다음 파일들로 구성된다:

| 계층 | 파일 | 설명 |
|------|------|------|
| Backend | `routers/<service>.py` | FastAPI 라우터 (CRUD + JSON persistence) |
| Flutter Service | `services/<service>_service.dart` | ChangeNotifier + HTTP calls |
| Flutter Screen 1 | `screens/<service>_request_screen.dart` | 요청 폼 (LocationSearchWidget 포함) |
| Flutter Screen 2 | `screens/<service>_bid_screen.dart` | 실시간 입찰 목록 + AI 추천 |
| Flutter Screen 3 | `screens/<service>_confirm_screen.dart` | 확정 애니메이션 + Back to Home |
| Home card | `home_screen.dart` | `_<Service>Card` 위젯 + `pushNamed` |

### 서비스 확장 순서 (완료 순)

1. 🍔 **Food Delivery** ← 완료
   - `food_delivery.py` · `food_delivery_service.dart` · 3 screens
   - LocationSearchWidget 적용 (delivery address)
   - Card: 보라색 그라디언트

2. 🚗 **Taxi** ← 완료 (2026-05-17)
   - `taxi_booking.py` · `taxi_service.dart` · 3 screens
   - LocationSearchWidget 적용 (pickup + dropoff)
   - Card: 초록-시안 그라디언트

3. 💆 **Massage/Spa** ← 완료 (2026-05-17)
   - `massage_booking.py` · `massage_service.dart` · 3 screens
   - LocationSearchWidget 적용 (service address)
   - Special: 5 service types grid, duration picker
   - Card: 퍼플-핑크 그라디언트
   - Reference: `references/massage-implementation.md`
   
   - Card: 퍼플-핑크 그라디언트
   - Reference: `references/massage-implementation.md`
   
4. 🏨 **Hotel** ← 완료 (2026-05-17)
   - `hotel_booking.py` · `hotel_service.dart` · screens exist
   - `location_search_widget.dart` 도입 완료
   - 홈화면 카드 추가
   - Route: `/hotel/request` 등록

---

## 📊 공급자 대시보드 (Supplier Dashboard) — Riverpod

2026-05-18: Customer-side (ChangeNotifier) 와 별개로, **공급자(Provider)가 주문 상태를 확인하는 대시보드**를 Riverpod으로 신규 구축.
2026-05-18: WebSocket 실시간 알림(C) 추가 — 새 주문/상태변경 시 대시보드 자동 갱신.

### 아키텍처 개요

```
Flutter SupplierDashboardScreen (ConsumerWidget)
  ├── supplierStatsProvider          → GET /supplier/stats
  ├── supplierOrdersProvider         → GET /supplier/orders?service_type=X
  ├── serviceFilterProvider          → StateProvider (all/hotel/food/massage/taxi)
  ├── supplierRealtimeProvider       → WebSocket /ws → supplier_register
  └── _updateOrderStatus()           → POST /supplier/order/status → invalidate
         │
         ▼
Caddy → /supplier/stats, /supplier/orders, /supplier/order* → localhost:8000
         (다른 /supplier/* 경로는 Flutter SPA fallback)
         │
         ▼
DADA-AI Server (/root/DADA-AI/server/) — FastAPI
  ├── app/routers/supplier_dashboard.py   ← API endpoints
  └── app/main.py                          ← WebSocket /ws (supplier_connections)
         │
         ▼
SQLite: supplier.db
  └── supplier_orders (id, service_type, customer_name, items, total_amount, status, ...)
```

### 서버 API — DADA-AI server (`/root/DADA-AI/server/app/routers/supplier_dashboard.py`)

⚠️ **두 개의 서버가 존재**: `/root/DADA-AI/server/` (port 8000 실제 운영중) vs `/root/liberty-web/server.py` (실행 안 됨). **반드시 DADA-AI 서버 쪽을 수정할 것.**

| 엔드포인트 | 메서드 | 설명 |
|-----------|:-----:|------|
| `/supplier/orders` | GET | 전체 주문 조회 (status, service_type 필터) |
| `/supplier/stats` | GET | 요약 통계 (오늘 매출/주문, 상태별 건수) |
| `/supplier/order` | POST | 새 주문 생성 (고객 → 공급자) |
| `/supplier/order/status` | POST | 주문 상태 변경 (확정/준비중/완료) |
| `/supplier/service-types` | GET | 서비스 타입 목록 (호텔/배달/마사지/택시) |

### DB 구조 (SQLite: `/root/liberty-web/supplier.db`)
```sql
CREATE TABLE supplier_orders (
  id TEXT PRIMARY KEY,
  supplier_id TEXT,
  service_type TEXT NOT NULL,       -- 'hotel' | 'food' | 'massage' | 'taxi'
  customer_name TEXT,
  customer_phone TEXT,
  items TEXT DEFAULT '{}',          -- JSON
  total_amount REAL DEFAULT 0,
  status TEXT DEFAULT 'pending',    -- pending → confirmed → preparing → completed
  note TEXT,
  created_at TEXT,
  confirmed_at TEXT,
  completed_at TEXT
);
```

### Flutter: Riverpod Provider 구조 (`lib/providers/dashboard_providers.dart`)

**Riverpod 버전 고정: `flutter_riverpod: ^2.6.1`** (^3.x는 freezed/web_socket_channel 등과 충돌)

```dart
// ── Simple state (StateProvider) ──
final serviceFilterProvider = StateProvider<String>((ref) => 'all');
// 사용: ref.read(serviceFilterProvider.notifier).state = 'hotel'

// ── Async stats (FutureProvider) ──
final supplierStatsProvider = FutureProvider<SupplierStats>((ref) async {
  final response = await client.get(Uri.parse('$baseUrl/supplier/stats'));
  return SupplierStats.fromJson(jsonDecode(response.body));
});

// ── Async orders with params (FutureProvider.family) ──
class OrderFilterParams {
  final String status;
  final String serviceType;
  // ... equals/hashCode required for family caching
}
final supplierOrdersProvider = FutureProvider.family<List<SupplierOrder>, OrderFilterParams>(
  (ref, params) async { ... },
);

// ── WebSocket realtime listener (Provider<void>) ──
// Connects to /ws, registers as 'supplier_register', invalidates on events
final supplierRealtimeProvider = Provider<void>((ref) {
  final channel = WebSocketChannel.connect(Uri.parse('$wsUrl/ws'));
  channel.sink.add(jsonEncode({'type': 'supplier_register'}));
  channel.stream.listen((data) {
    final msg = jsonDecode(data as String);
    if (msg['type'] == 'new_order' || msg['type'] == 'order_status_changed') {
      ref.invalidate(supplierStatsProvider);
      ref.invalidate(supplierOrdersProvider(const OrderFilterParams()));
    }
  }, onDone: () => Future.delayed(const Duration(seconds: 5), connect));
  // Auto-reconnect on error
});
```

### 대시보드 화면 (`lib/screens/supplier_dashboard_screen.dart`)

```dart
class SupplierDashboardScreen extends ConsumerWidget {
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    ref.watch(supplierRealtimeProvider); // Activate WebSocket listener
    final statsAsync = ref.watch(supplierStatsProvider);
    final filter = ref.watch(serviceFilterProvider);
    final ordersAsync = ref.watch(supplierOrdersProvider(OrderFilterParams(serviceType: filter)));

    statsAsync.when(
      data: (stats) => _StatsCards(stats: stats),
      loading: () => const _ShimmerStats(),
      error: (_, __) => const SizedBox.shrink(),
    );
  }

  // Mutation helper (Riverpod 2.x does NOT have built-in mutation)
  Future<void> _updateOrderStatus(WidgetRef ref, String orderId, String newStatus) async {
    await client.post(...);
    ref.invalidate(supplierStatsProvider);
    ref.invalidate(supplierOrdersProvider(const OrderFilterParams()));
  }
}
```

### WebSocket 서버 구현

FastAPI 메인 (`app/main.py`)에서:

```python
supplier_connections: dict[str, WebSocket] = {}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    ...
    elif msg_type == "supplier_register":
        supplier_connections[client_id] = websocket

# Broadcast helper (in supplier_dashboard.py):
async def broadcast_supplier_event(event_type: str, data: dict):
    from app.main import supplier_connections
    payload = json.dumps({"type": event_type, **data})
    for cid, ws in supplier_connections.copy().items():
        try: await ws.send_text(payload)
        except: supplier_connections.pop(cid, None)
```

API 엔드포인트에서 broadcast 호출:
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

### 5. 서비스 요청 → 대시보드 자동 연동 (Auto-sync Module)

When a customer creates a request through **hotel/food/massage**, the new `supplier_integration` module auto-creates a `supplier_orders` entry and broadcasts via WebSocket. This bridges the customer-facing bidding system (JSON files) with the supplier dashboard (SQLite + WS).

Key design decisions:
- **try/except wrapper** — integration failures never break the customer's request
- **Lazy imports** — `sync_to_supplier` imported inside the endpoint to avoid circular deps
- **Service-specific data mapping** — each service maps its fields to the `supplier_orders` schema

```python
# Shared pattern added to each service's create_request endpoint:
try:
    from app.routers.supplier_integration import sync_to_supplier
    await sync_to_supplier(
        service_type="hotel",  # or "food" / "massage"
        items={...},           # service-specific fields
        total_amount=float(req.max_budget or 0),
        note="...",
    )
except Exception as e:
    logger.warning(f"Supplier sync failed: {e}")
```

📄 Full implementation: `dada-ai-development` skill → **`references/service-integration-module.md`**  
📁 Module location: `app/routers/supplier_integration.py` (on DADA-AI server)

### 홈화면 진입 경로

SupplierDashboard 아이콘(**누락 금지**):
1. **홈화면 서비스 카드 목록** 하단에 `_DashboardCard()` 추가 (Hotel 카드 아래)
2. `Navigator.push(context, MaterialPageRoute(builder: (_) => const SupplierDashboardScreen()))`
3. 그라데이션: 보라(#7C5CFC) → 파랑(#3B82F6)

### Caddy 라우팅 규칙

API 경로는 `handle` 블록으로 명시적 등록, Flutter SPA 라우트는 `handle { @not_file ... }` fallback:

```
handle /supplier/stats { reverse_proxy localhost:8000 }
handle /supplier/orders { reverse_proxy localhost:8000 }
handle /supplier/service-types { reverse_proxy localhost:8000 }
handle /supplier/order* { reverse_proxy localhost:8000 }

handle {
  @not_file { not file }
  rewrite @not_file /index.html
  file_server
}
```

⚠️ **절대 `try_files`를 API proxy와 함께 쓰지 말 것** — `try_files`는 `handle`보다 먼저 실행되어 API 요청을 index.html로 리다이렉트함.
⚠️ **절대 `/supplier/*` 와일드카드로 API proxy하지 말 것** — `/supplier/dashboard`가 Flutter 라우트이므로 API로 잡히면 404 발생.

### 상태값 흐름
```
pending(고객주문) → confirmed(공급자확정) → preparing(준비중) → completed(완료)
                                                                  cancelled(취소)
```

### 파일 위치
- **Providers**: `lib/providers/dashboard_providers.dart`
- **Screen**: `lib/screens/supplier_dashboard_screen.dart`
- **Entry**: 홈화면 → Dashboard 📋 카드 (탭하면 Navigator.push)
- **서버**: `app/routers/supplier_dashboard.py` (+ `app/main.py`에 router 등록)
- **DB**: `/root/liberty-web/supplier.db` (DADA-AI server 실행 시 자동 생성)
- **참고**: `references/supplier-dashboard-websocket.md` — WebSocket 실시간 구현 상세
- **참고**: `references/service-integration-module.md` — 서비스 요청 → 대시보드 자동 연동

### 함정 (Pitfalls)
1. **Riverpod + provider 혼용**: `flutter_riverpod`와 `provider` 모두 `ChangeNotifierProvider`를 export. `hide ChangeNotifierProvider` 필수:
   ```dart
   import 'package:flutter_riverpod/flutter_riverpod.dart' hide ChangeNotifierProvider;
   import 'package:provider/provider.dart';
   ```
2. **Riverpod 버전**: `^2.6.1`로 고정. ^3.x는 freezed/web_socket_channel과 의존성 충돌 발생.
3. **Mutation 후 refresh**: `ref.invalidate()`는 fire-and-forget. mutation 호출 직후 같은 provider를 다시 읽으면 이전 상태일 수 있음.
4. **`@riverpod` annotation 사용 불가**: `riverpod_generator` + `build_runner` 없으면 코드 생성 사용 불가. 수동 `FutureProvider`, `StateProvider` 패턴 사용.
5. **dart2js + `>>>` nested generics**: `FutureProvider<List<Map<String, String>>>((ref)` 형태에서 `>>>`가 dart2js에서 right-shift로 파싱됨. 해결책: line break로 `>>>`와 `(` 분리:
   ```dart
   final p = FutureProvider<List<Map<String, String>>>(
     (ref) async { ... }  // ✅ 줄바꿈으로 >>> 와 ( 분리
   );
   ```
6. **WebSocket 재연결**: `onDone`과 `onError`에서 각각 재연결 로직 필요. `Provider<void>`는 ref.onDispose에서 channel.sink.close() 필수.
7. **서버 이중화 주의**: `/root/DADA-AI/server/` (port 8000, 실제 운영) vs `/root/liberty-web/server.py` (실행 안 됨). 수정할 때 반드시 확인.
8. **Copy-paste 버그 (massage_booking.py)**: `massage_booking.py:75`에 `from app.main import food_connections`가 있는데, 이는 `food_delivery.py`를 복사하면서 수정하지 않은 버그. 마사지 이벤트가 food 연결 풀로 전송됨. massage를 다룰 때 `supplier_connections` 또는 별도 `massage_connections`로 수정 필요.
9. **Duplicate return/decorator after patch**: `patch` 도구로 endpoint 함수를 수정할 때, 원본 `return` 문이나 `@router` 데코레이터가 중복으로 남을 수 있음. patching 후 반드시 파일을 다시 읽어 중복 라인이 없는지 확인할 것. 실제 사례: `massage_booking.py` `create_massage_request()`에 `sync_to_supplier` 코드를 `patch`한 후 `return {…}` 문이 2개, `@router.post(…)` 데코레이터가 2개 생겼었음.

