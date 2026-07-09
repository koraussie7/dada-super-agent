# 하단 네비게이션 (Bottom Navigation) 구조

## 개요
`lib/widgets/bottom_nav.dart`의 `MainBottomNav` 위젯에서 관리. **커스텀 AnimatedBuilder** 기반 2-row 네비게이션 (expandable). `_allItems` 13개, `_screens` 13개.

## 현재 메뉴 구성 (2026-05-24 기준)

### Row 1 (항상 표시)

| 인덱스 | 아이콘 | 레이블 | 스크린 파일 |
|--------|--------|--------|------------|
| 0 | `Icons.home_rounded` | 홈 | `home_screen.dart` |
| 1 | `Icons.grid_view_rounded` | 서비스 | `services_screen.dart` |
| 2 | `Icons.account_balance_wallet_rounded` | 지갑 | `vultisig_wallet_screen.dart` |
| 3 | `Icons.keyboard_voice_rounded` | 음성 | `market_screen.dart` |

### Row 2 (토글 확장)

| 인덱스 | 아이콘 | 레이블 | 스크린 파일 |
|--------|--------|--------|------------|
| 4 | `Icons.storefront` | Market | `dashboard_screen.dart` |
| 5 | `Icons.dashboard` | DS | `dropship_screen.dart` |
| 6 | `Icons.local_shipping_rounded` | 드랍쉬핑 | `live_shopping_screen.dart` |
| 7 | `Icons.live_tv` | 라이브쇼핑 | `loops_direct_screen.dart` |
| 8 | `Icons.play_circle_filled` | Loops | `contacts_screen.dart` |
| 9 | `Icons.chat_bubble_rounded` | 채팅 | `blockchain_status_screen.dart` |
| 10 | `Icons.hub_rounded` | 블록체인 | `blockchain_status_screen.dart` |
| 11 | `Icons.map_rounded` | 지도 | **`map_screen.dart`** |
| 12 | `Icons.settings` | 설정 | `settings_screen.dart` |

> ⚠️ Row 2 스크린 인덱스와 아이콘 레이블 간 불일치 있음 (`_allItems` 인덱스 = `_screens` 인덱스, 레이블은 참고용)

## 네비게이션 구조

```dart
final List<_NavItem> _allItems = const [
  _NavItem(Icons.home_rounded, '홈'),           // 0
  _NavItem(Icons.grid_view_rounded, '서비스'),    // 1
  _NavItem(Icons.account_balance_wallet_rounded, '지갑'), // 2
  _NavItem(Icons.keyboard_voice_rounded, '음성'), // 3
  _NavItem(Icons.storefront, 'Market'),          // 4
  _NavItem(Icons.dashboard, 'DS'),               // 5
  _NavItem(Icons.local_shipping_rounded, '드랍쉬핑'), // 6
  _NavItem(Icons.live_tv, '라이브쇼핑'),          // 7
  _NavItem(Icons.play_circle_filled, 'Loops'),   // 8
  _NavItem(Icons.chat_bubble_rounded, '채팅'),   // 9
  _NavItem(Icons.hub_rounded, '블록체인'),       // 10
  _NavItem(Icons.map_rounded, '지도'),            // 11
  _NavItem(Icons.settings, '설정'),              // 12
];

final List<Widget> _screens = const [
  HomeScreen(),              // 0
  ServicesScreen(),          // 1
  VultisigWalletScreen(),    // 2 ← 지갑
  MarketScreen(),            // 3
  DashboardScreen(),         // 4
  DropshipScreen(),          // 5
  LiveShoppingScreen(),      // 6
  LoopsDirectScreen(),       // 7
  ContactsScreen(),          // 8
  BlockchainStatusScreen(),  // 9
  BlockchainStatusScreen(),  // 10
  MapScreen(),               // 11 ← 지도
  SettingsScreen(),          // 12
];
```

## 메뉴 변경 패턴

### 메뉴 추가/제거 시 5군데 수정 필요
1. **import** — 새 스크린 파일 import 추가
2. **`_allItems` 리스트** — `_NavItem(icon, label)` 추가
3. **`_screens` 리스트** — 스크린 위젯 추가 (인덱스 align)
4. **`_row1Indices` / `_row2Indices`** — row 그룹에 인덱스 포함
5. **FAB actions** — `_onFabAction`에서 `_navigateTo(index)` 사용 시 인덱스 확인

### 디자인 특징
- Gradient header, rounded containers, FAB speed dial (5 actions)
- 색상: `selectedItemColor: Colors.deepPurpleAccent`, `unselectedItemColor: Colors.grey`
- 배경: `bgColor.withValues(alpha: 0.95)` + 상단 border
- 애니메이션: `AnimationController` + `CurvedAnimation(easeOutCubic)`

## 참고: 지갑 메뉴 변경 (2026-05-24)
- `RewardScreen()` → `VultisigWalletScreen()` 으로 교체
- RewardScreen 제거됨 (리더보드는 DS/대시보드에서 접근 가능)

## 참고: 지도 메뉴 추가 (2026-05-24)
- `MapScreen()` 추가 (인덱스 11, 설정 앞)
- CoMaps/Organic Maps 엔진 기반 (`agus_maps_flutter`)
- 딥링크: Organic Maps (`om://`) + OsmAnd (`osmand://`)
- 자세한 내용: `references/co-maps-integration.md`
