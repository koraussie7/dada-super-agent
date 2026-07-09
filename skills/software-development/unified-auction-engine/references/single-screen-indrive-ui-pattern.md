# Single-Screen inDrive UI Pattern (FoodPanda Clone)

## 개요
DADA-AI의 3-스크린 경매 패턴 (Request → Bid → Confirm) 과 달리,
**FoodPanda Clone 프로젝트** (`/root/FoodPanda-Flutter-Clone-User/`) 에서 사용한
**단일 스크린 inDrive 스타일 UI 패턴**.

모든 로직이 한 파일 안에서 state로 처리되며, mock data로 프로토타이핑.

## 구현 파일

| 서비스 | 파일 | 그라데이션 |
|-------|------|-----------|
| 🍽️ 식당 | `lib/screens/restaurant_screen.dart` | 🔴 #FF512F → #DD2476 |
| 💆 마사지 | `lib/screens/massage_screen.dart` | 🟣 #7C4DFF → #448AFF |
| 🏨 호텔 | `lib/screens/hotel_screen.dart` | 🟠 #FF6B35 → #F7C948 |
| 🚕 택시 | `lib/screens/taxi_screen.dart` | 🔵 #00B4DB → #0083B0 |

## 공통 State 패턴

```dart
class _ScreenState extends State<Screen> {
  int _price = 50000;           // 사용자 제안 가격
  bool _isSearching = false;    // 로딩 상태
  bool _showResults = false;    // 결과 리스트 표시
}
```

## 공통 UI 플로우

```
┌─────────────────────────────┐
│ Step 1: 위치/조건 입력       │  (TextField + Row)
├─────────────────────────────┤
│ Step 2: 💰 가격 제안         │  (Container + Slider + Chips)
│   - 큰 글씨 가격 표시         │
│   - Slider로 조정            │
│   - 빠른 선택 Chips          │
├─────────────────────────────┤
│ Step 3: 🚀 요청 버튼         │  (ElevatedButton, full-width)
│   - ₩{price} 으로 {서비스}   │
│   - 로딩 중: ProgressIndicator│
├─────────────────────────────┤
│ Step 4: ⏳ 검색중...          │  (LinearProgressIndicator)
│   - 2초 후 mock 결과 표시     │
├─────────────────────────────┤
│ Step 5: 👥 제공자 리스트      │  (ListView + Card)
│   - 베스트 매치 강조 (배지)    │
│   - 프로필/이름/평점/가격      │
│   - 도착시간/거리             │
├─────────────────────────────┤
│ Step 6: ✅ 확인 BottomSheet   │  (showModalBottomSheet)
│   - 체크 아이콘               │
│   - 확정 메시지              │
│   - 상세 정보 카드            │
└─────────────────────────────┘
```

## 핵심 Widget: ServiceCard

```dart
// lib/widgets/service_card.dart
ServiceCard(
  title: '식당',
  subtitle: '내 예산으로 제안',
  icon: Icons.restaurant_menu,
  gradientColors: [Color(0xFFFF512F), Color(0xFFDD2476)],
  badge: 'inDrive',  // 선택적 뱃지
  onTap: () => Navigator.pushNamed(context, '/restaurant'),
)
```

2×2 GridView로 홈화면에 배치:
```dart
GridView.count(
  crossAxisCount: 2,
  shrinkWrap: true,
  physics: NeverScrollableScrollPhysics(),
  childAspectRatio: 0.85,
  // ... 4개의 ServiceCard
)
```

## DADA-AI 3-스크린 패턴과의 차이점

| 항목 | FoodPanda Clone (이 패턴) | DADA-AI Server |
|------|--------------------------|----------------|
| 스크린 수 | 1개 (all-in-one) | 3개 (Request → Bid → Confirm) |
| 상태관리 | `setState()` | `ChangeNotifier` / `Riverpod` |
| 데이터 | Mock data (hardcoded) | FastAPI + SQLite/JSON |
| 위치검색 | 단순 TextField | `LocationSearchWidget` (Google Maps) |
| 실시간 | `Future.delayed` (가짜) | WebSocket (실시간 bidding) |
| 프로젝트 경로 | `/root/FoodPanda-Flutter-Clone-User/` | `/root/DADA-AI/server/` + Flutter |

## FAB (FloatingActionButton) + BottomAppBar 통합

**2026-05-23 추가:** Navbar를 `BottomNavigationBar` → `BottomAppBar` + `FloatingActionButton` 로 변경.

### 구현 (`lib/screens/main_shell.dart`)

```dart
Scaffold(
  floatingActionButton: FloatingActionButton(
    onPressed: _onPlusButtonPressed,
    backgroundColor: Colors.transparent,
    elevation: 0,
    child: Container(
      width: 60,
      height: 60,
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [Color(0xFFAA55FF), Color(0xFF7C4DFF)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        shape: BoxShape.circle,
        boxShadow: [
          BoxShadow(
            color: Colors.deepPurple.withAlpha(100),
            blurRadius: 12,
            offset: Offset(0, 4),
          ),
        ],
      ),
      child: Icon(Icons.add, color: Colors.white, size: 30),
    ),
  ),
  floatingActionButtonLocation: FloatingActionButtonLocation.endDocked,
  bottomNavigationBar: BottomAppBar(
    shape: CircularNotchedRectangle(),
    notchMargin: 6,
    color: Colors.white,
    child: Row(
      mainAxisAlignment: MainAxisAlignment.spaceAround,
      children: [ /* nav items */ ],
    ),
  ),
)
```

### FAB BottomSheet 메뉴

FAB 클릭 시 `showModalBottomSheet` 로 메뉴 표시:
```dart
void _onPlusButtonPressed() {
  showModalBottomSheet(
    context: context,
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
    ),
    builder: (context) => SafeArea(
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        _menuItem(Icons.visibility, '비전', 'https://privseai.com/vision'),
        _menuItem(Icons.info, '다낭정보', 'https://privseai.com/danang'),
      ]),
    ),
  );
}

Widget _menuItem(IconData icon, String label, String url) {
  return ListTile(
    leading: Icon(icon, color: Colors.deepPurple),
    title: Text(label),
    trailing: Icon(Icons.open_in_new, size: 18, color: Colors.grey),
    onTap: () async {
      Navigator.pop(context);
      final uri = Uri.parse(url);
      if (await canLaunchUrl(uri)) {
        await launchUrl(uri, mode: LaunchMode.externalApplication);
      }
    },
  );
}
```

### Navbar 아이템 스타일
- 선택된 아이템: 보라색 (`Color(0xFF7C4DFF)`)
- 미선택: 회색
- `_navItem()` — GestureDetector + Column(Icon + Text)

## 사용법 (서비스 추가 시)

1. `lib/screens/<service>_screen.dart` 생성
   - `_price` state + 슬라이더
   - Mock provider list
   - 3단계 UI (요청 → 로딩 → 리스트)
2. `lib/router.dart` 에 route 등록
3. `lib/home_screen/screens/home_screen.dart` 에 ServiceCard 추가
4. import 3군데 추가 (screen, router, service_card)

## 함정
- `Navigator.pushNamed`의 route name과 router.dart의 case 이름 일치 확인
- GridView는 `NeverScrollableScrollPhysics()` + `shrinkWrap: true` 필수 (CustomScrollView 내부에서 사용 시)
- BottomSheet의 `showModalBottomSheet`는 context가 Scaffold를 벗어나면 에러 — 같은 context 사용
- `url_launcher` 패키지 사용 시 `canLaunchUrl` → `launchUrl(mode: LaunchMode.externalApplication)` 패턴

### Flutter Web Build — const 관련 dart2js 컴파일 에러

**문제:** 최신 Flutter/Dart (3.44+/Dart 3.12+)에서 dart2js가 아래 패턴을 const로 판단하지 못함:

1. **String interpolation in const widget:**
   ```dart
   // ❌ 컴파일 에러: Not a constant expression
   const Text('₩$_price 으로 주문하기')
   
   // ✅ 수정: const 제거
   Text('₩$_price 으로 주문하기')
   ```

2. **Method call (.withAlpha) in const context:**
   ```dart
   // ❌ 컴파일 에러: Not a constant expression
   const LinearProgressIndicator(
     backgroundColor: Color(0xFFFF512F).withAlpha(20),
   )
   
   // ✅ 수정: const 제거
   LinearProgressIndicator(
     backgroundColor: Color(0xFFFF512F).withAlpha(20),
   )
   ```

**원인:** Dart 3.12+에서 `const` 평가 규칙이 강화됨. 문자열 보간(`$_price`)과 인스턴스 메서드 호출(`.withAlpha()`)은 더 이상 const expression으로 허용되지 않음.

**디버깅 팁:** `flutter build web --release 2>&1 | grep -B2 "constant expression\|Not a const"` 로 정확한 라인 확인 가능.
