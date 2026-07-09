# Navigation Architecture

> DADA-AI Flutter app navigation design patterns (current as of May 2026).

## Overview: Core 5 + Drawer

Navigation is split into two layers:

| Layer | Component | Items | Behavior |
|-------|-----------|-------|----------|
| **Core** | BottomNavigationBar | 5 items | `IndexedStack` preserves screen state |
| **Supplemental** | Animated Drawer | ~10 items in 3 categories | Each pushes a named route (`Navigator.pushNamed`) |

```
┌─ Bottom Nav ──────────────────────────────────┐
│  [☰]  [홈]  [Loops]  [Market]  [채팅]  [그룹]   │  ← 5 core + hamburger
└───────────────────────────────────────────────┘
        tap ☰
        ↓
┌─ Drawer ──────────────────────────────────────┐
│  🔵 DADA-AI / Liberty Reach                   │
│  ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ │
│  📱 SERVICES                                  │
│    ■ DS Dashboard      (purple #8B5CF6)       │
│    ■ Reward            (gold   #F59E0B)       │
│    ■ Wallet            (green  #10B981)       │
│    ■ Blockchain        (blue   #3B82F6)       │
│  ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ │
│  ✨ HYPERSPACE                                │
│    ■ AI Chat           (red    #F02C56)       │
│    ■ Pod               (pink   #EC4899)       │
│    ■ Earnings          (cyan   #22D3EE)       │
│  ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ │
│  ⋯ MORE                                       │
│    ■ Contacts          (purple #A78BFA)       │
│    ■ Settings          (gray   #94A3B8)       │
│    ■ Business          (orange #F97316)       │
│    ■ Admin             (red    #EF4444)       │
├───────────────────────────────────────────────┤
│  ♥ DADA-AI v0.1                          </>  │
└───────────────────────────────────────────────┘
```

## Core 5 Bottom Nav Items

| Index | Icon | Label | Screen File |
|-------|------|-------|-------------|
| 0 | 🏠 `home_rounded` | 홈 | `home_screen.dart` |
| 1 | 🔄 `play_circle_filled` | Loops | `loops_direct_screen.dart` |
| 2 | 🏪 `store_rounded` | Market | `liberty_market_screen.dart` |
| 3 | 💬 `chat_rounded` | 채팅 | `chat_list_screen.dart` |
| 4 | 👥 `groups_rounded` | 그룹 | pushes route `/group/create` |

### Implementation

```dart
// widgets/bottom_nav.dart
const List<_BottomNavItem> _navItems = [
  _BottomNavItem(Icons.home_rounded, '홈', HomeScreen.new),
  _BottomNavItem(Icons.play_circle_filled, 'Loops', LoopsDirectScreen.new),
  _BottomNavItem(Icons.store_rounded, 'Market', LibertyMarketScreen.new),
  _BottomNavItem(Icons.chat_rounded, '채팅', ChatListScreen.new),
  _BottomNavItem(Icons.groups_rounded, '그룹', null, routeName: '/group/create'),
];
```

The hamburger button (`☰`) next to the 5 nav items opens the drawer via `_scaffoldKey.currentState?.openDrawer()`.

## Drawer Items and Routes

Drawer items push named routes defined in `main.dart`:

| Drawer Label | Route | Screen File |
|-------------|-------|-------------|
| DS Dashboard | `/ds/dashboard` | `ds_screen.dart` |
| Reward | `/reward` | `reward_screen.dart` |
| Wallet | `/wallet` | `wallet_screen.dart` |
| Blockchain | `/blockchain/dashboard` | `blockchain_dashboard_screen.dart` |
| AI Chat | `/hyperspace/chat` | `hyperspace_ai_chat_screen.dart` |
| Pod | `/hyperspace/pod` | `hyperspace_pod_screen.dart` |
| Earnings | `/hyperspace/earnings` | `hyperspace_earnings_screen.dart` |
| Contacts | `/contacts` | `contacts_screen.dart` |
| Settings | `/settings` | `settings_screen.dart` |
| Business | `/supplier/dashboard` | `business_dashboard_screen.dart` |
| Admin | `/admin/point` | `admin_point_approval_screen.dart` |

### Route Registration Pattern

```dart
// main.dart — all drawer routes registered here
routes: {
  '/auth': (_) => const AuthScreen(),
  ...
  '/ds/dashboard': (_) => const DSScreen(),
  '/reward': (_) => const RewardScreen(),
  '/wallet': (_) => const WalletScreen(),
  '/contacts': (_) => const ContactsScreen(),
  '/settings': (_) => const SettingsScreen(),
  ...
}
```

Import all screen files in `main.dart`:
```dart
import 'screens/wallet_screen.dart';
import 'screens/ds_screen.dart';
import 'screens/reward_screen.dart';
import 'screens/contacts_screen.dart';
import 'screens/settings_screen.dart';
```

## Animated Drawer Widget

See `widgets/animated_drawer.dart` for the implementation. Key features:

- **3 categories**: Services, Hyperspace, More — each with section header
- **Per-item accent colors** — unique color per item for hover glow
- **Staggered entry animation** — 400ms controller, items slide in sequentially (0.05×index delay)
- **Dark theme** — background `#0B1120`, white text
- **Hover glow** — colored background + border on desktop hover (`MouseRegion`)
- **Gradient logo header** — `F02C56` primary color gradient circle

Drawer is wrapped in Flutter's `Drawer` widget from `Scaffold`:
```dart
Scaffold(
  key: _scaffoldKey,
  drawer: Drawer(
    width: MediaQuery.of(context).size.width * 0.78,
    elevation: 0,
    child: DADADrawer(
      currentIndex: _currentIndex,
      onItemSelected: (index, routeName) {
        Navigator.of(context).pop(); // close drawer
        if (routeName != null) {
          Navigator.of(context).pushNamed(routeName);
        }
      },
    ),
  ),
  ...
)
```

## DS Screen (Legacy Secondary Launcher)

The DS screen at `ds_screen.dart` still exists but is now accessed through the Drawer (`/ds/dashboard` route), not as a bottom nav tab. It serves as a centralized launcher for:

- **Puter Apps** — Cards that open Puter-hosted web apps (Team Chat, Terminal, Dashboard, NEMU) via `url_launcher`
- **Flutter Screens** — Cards that navigate to other Flutter screens (Hyperspace, ISEK, AGiXT)
- **Server Status** — Real-time status indicators

## Changes from Previous Architecture (Pre-May 2026)

The old 7-tab expandable bottom nav was replaced with 5-core + drawer:

| Aspect | Old | New |
|--------|-----|-----|
| Bottom nav items | 7 (expandable to 11) | 5 (fixed) |
| Secondary features | Expandable 2nd row | Drawer categories |
| Navigation method | IndexedStack for all | Core: IndexedStack; Drawer: routes |
| DS screen | Bottom nav tab | Drawer item (route) |

## Related Files

- `widgets/bottom_nav.dart` — Main navigation scaffold
- `widgets/animated_drawer.dart` — Animated drawer widget
- `lib/main.dart` — Route registrations + Startup
- `flutter-web` skill → `references/flutter-animated-drawer.md` — Generic pattern reference
- `references/ui-navigation-preferences.md` — Historical preferences (pre-drawer era)
