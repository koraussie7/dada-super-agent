# Flutter Web App Patterns (Privseai Stack)

Common Flutter patterns used when building and modifying the Liberty Reach / DADA-AI app.

## Source Structure

```
/root/liberty-reach/flutter_app/
├── lib/
│   ├── main.dart                    ← App entry, providers, theme, routing
│   ├── screens/                     ← One file per screen
│   ├── widgets/                     ← Reusable widgets (bottom_nav, map_view, etc.)
│   ├── features/                    ← Feature modules (loops, chat, reward, voice)
│   ├── services/                    ← API/business logic services
│   ├── core/                        ← Design system, constants, theme
│   └── src/rust/                    ← Flutter Rust Bridge generated code
├── pubspec.yaml
└── build/web/                       ← Build output (deployed)
```

## Bottom Navigation Bar

The app uses a custom `MainBottomNav` widget at `lib/widgets/bottom_nav.dart`.

### Structure

```dart
class MainBottomNav extends StatefulWidget { ... }
class _MainBottomNavState extends State<MainBottomNav> {
  int _currentIndex = 0;
  bool _expanded = false;
  late AnimationController _animCtrl;

  final List<Widget> _screens = [
    const HomeScreen(),
    const ServicesScreen(),
    const RewardScreen(),
    const MarketScreen(),
    const DashboardScreen(),
    const LoopsDirectScreen(),
    const ContactsScreen(),
    const BlockchainStatusScreen(),
    const SettingsScreen(),
  ];
  // ...
}
```

### Two-Row Expandable Layout

The bottom nav has two rows. Row 1 (always visible) shows 3 main items + the FAB button. Row 2 (toggled via ▲ handle) shows the remaining items.

```dart
final List<int> _row1Indices = [0, 1, 2];  // 홈, 서비스, 지갑
final List<int> _row2Indices = [3, 4, 5, 6, 7, 8];  // Market, DS, Loops, 채팅, 블록체인, 설정
```

**Pitfall:** The `_rowIndices` lists and `_allItems` list must be kept in sync with `_screens`. Adding/removing screens requires updating BOTH the screen list AND the nav item labels AND the row index lists.

### FAB Speed Dial Menu

The [+] button in the bottom nav bar opens an animated speed dial menu with action items. Each item uses `SlideTransition` + staggered `Opacity` for sequential reveal. Visual layout (Positioned bottom-right):

```
 🔤 번역              ← slides 5th (rightmost)
 🌐 QR                ← slides 4th
 📷 카메라             ← slides 3rd
 💬 AI 챗             ← slides 2nd
 🎁 럭키휠             ← slides 1st (closest to FAB)
         [+]          ← FAB button (rotates 135° when open)
```

### 🔴 Critical: FAB Actions Must Connect to Real Services

**Do NOT leave FAB actions as placeholders.** Every speed dial item must navigate to a real screen or perform a real action:

```dart
Future<void> _onFabAction(String action) async {
  _fabCtrl.reverse();
  setState(() => _fabExpanded = false);
  switch (action) {
    case 'ai_chat':
      Navigator.push(context, MaterialPageRoute(builder: (_) => const ChatScreen()));
      break;
    case 'camera':
      final picker = ImagePicker();
      await picker.pickImage(source: ImageSource.camera);
      break;
    case 'qrcode':
      Navigator.push(context, MaterialPageRoute(builder: (_) => const QrScanScreen()));
      break;
    case 'translate':
      Navigator.push(context, MaterialPageRoute(builder: (_) => const AiVoiceScreen()));
      break;
    case 'lucky_wheel':
      setState(() => _currentIndex = 2);  // Navigate to RewardScreen
      break;
  }
}
```

**Pitfall:** `ScaffoldMessenger.of(context).showSnackBar(...)` with "기능 준비 중" messages is unacceptable for production — users will report it as a bug. If a feature doesn't exist yet, either gate behind a feature flag or navigate to the closest existing screen.

FAB actions use either:
- `Navigator.push(context, MaterialPageRoute(...))` — for screens NOT in the IndexedStack
- `setState(() => _currentIndex = N)` — for screens already in the bottom nav's `_screens` list

### Adding/Removing Tabs

1. Edit the `_screens` list — add or remove entries
2. Edit `BottomNavigationBar` `items` list — match labels/icons
3. If removing a screen file that's no longer needed, delete its import
4. Restructure screens into parent screens when merging tabs (e.g., DS tab contains sub-tabs for Apps, Contacts, and links to Settings)

### Pitfalls

- The `_screens` list and `items` list MUST have the same length. A mismatch causes `RangeError` at runtime.
- Remove unused imports from `bottom_nav.dart` when deleting a tab to avoid compile warnings.

## TabBar Within a Screen

When a single bottom-nav tab needs sub-navigation (e.g., DS tab has Apps + Contacts):

```dart
class _DSScreenState extends State<DSScreen> with SingleTickerProviderStateMixin {
  late TabController _tabController;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 2, vsync: this);
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: ...,
        bottom: TabBar(
          controller: _tabController,
          indicatorColor: AppColors.primary,
          labelColor: AppColors.primary,
          unselectedLabelColor: AppColors.textMuted,
          tabs: const [
            Tab(icon: Icon(Icons.apps_rounded), text: 'Apps'),
            Tab(icon: Icon(Icons.people_alt_rounded), text: 'Contacts'),
          ],
        ),
      ),
      body: TabBarView(
        controller: _tabController,
        children: [
          _buildAppsTab(context),
          _buildContactsTab(context),
        ],
      ),
    );
  }
}
```

### Pitfalls
- `SingleTickerProviderStateMixin` is required — not `TickerProviderStateMixin` for a single TabController.
- Always dispose the `TabController` in `dispose()`.
- Tab text + icon style needs explicit `labelColor`/`unselectedLabelColor` with the dark theme.

## Opening External URLs

When a Flutter screen needs to open a browser URL, use `dart:html` `window.open` for web-only apps. This is simpler and avoids silent failures from `url_launcher`'s `canLaunchUrl` check.

### Pattern (for web-only Flutter apps)

```dart
import 'dart:html' as html;

void _openUrl(String url) {
  html.window.open(url, '_blank');
}
```

Usage in a grid/list item:
```dart
// Model with optional URL
class _AppItem {
  final String emoji;
  final String name;
  final String? url;  // null = non-clickable
  const _AppItem({required this.emoji, required this.name, this.url});
}

// In build method:
return GestureDetector(
  onTap: item.url != null ? () => _openUrl(item.url!) : null,
  child: /* ... */,
);
```

### Alternative (cross-platform or WASM)

For cross-platform builds or WASM (`--wasm`) targets, use `url_launcher` but **skip `canLaunchUrl`** — it returns `false` for `https://` on web, causing silent failure:

```dart
import 'package:url_launcher/url_launcher.dart';

Future<void> _openUrl(String url) async {
  // Do NOT guard with canLaunchUrl — it silently returns false on web
  await launchUrl(Uri.parse(url), webOnlyWindowName: '_blank');
}
```

### Pitfalls

- `canLaunchUrl` returns `false` for `https://` on Flutter web → the button silently does nothing
- Always use `_blank` for `webOnlyWindowName` so the app stays in the current tab
- `dart:html` will NOT work in WASM builds; use `url_launcher` for those

## Liberty Market Screen (Map + Categories + Orders)

The Market screen at `lib/screens/liberty_market_screen.dart` demonstrates:

- **Map**: Uses `flutter_map` + OpenStreetMap dark tiles (`cartocdn.com/dark_all`)
- **Category tabs**: Custom row of selectable chips (Food/Taxi/Massage/Hotel)
- **Order cards**: ListView items showing price, distance, bids, rating
- **Markers**: Price labels on map markers for active orders
- **FAB**: FloatingActionButton.extended with gradient background

### Dependencies

```yaml
flutter_map: ^7.0.2
latlong2: ^0.9.1
```

### Map Tile URL

```dart
TileLayer(
  urlTemplate: 'https://a.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
  userAgentPackageName: 'com.liberty.reach',
)
```

Add tile domain to Caddy CSP `connect-src` and `img-src`:
```
https://*.cartocdn.com https://*.carto.com
```

## Theme Constants

```dart
// From lib/core/design_system/app_colors.dart
AppColors.primary       // #F02C56 (pink/red accent)
AppColors.surface       // #0F172A (dark slate)
AppColors.surfaceLight  // #1E293B
AppColors.scaffoldBg    // #020617 (near-black)
AppColors.textSecondary // #94A3B8
AppColors.textMuted     // #64748B
```

## Build & Deploy

```bash
# Build
cd /root/liberty-reach/flutter_app
/opt/flutter/bin/flutter build web --release

# Deploy to privseai.com
rm -rf /var/www/privseai/build/web
cp -r build/web /var/www/privseai/build/web

# Also deploy to muhantube.com / dada.privseai.com
rm -rf /root/liberty-web/flutter-app
cp -r build/web /root/liberty-web/flutter-app

# Reload Caddy
caddy reload --config /etc/caddy/Caddyfile
```
