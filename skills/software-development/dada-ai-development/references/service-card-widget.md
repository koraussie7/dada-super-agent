# ServiceCard Widget & FAB Service Grid

> Created: 2026-05-23 | Widget: `lib/widgets/service_card.dart`
> Context: MainShell refactor (BottomAppBar + FAB) + service grid injection into home_screen

## ServiceCard Widget

A reusable gradient card widget for service category tiles on the home screen.

### Usage

```dart
ServiceCard(
  title: '푸드',
  subtitle: '음식을 주문하세요',
  icon: Icons.restaurant,
  gradientColors: [Color(0xFFFF512F), Color(0xFFDD2476)],
  badge: '50% 할인',        // optional
  onTap: () => Navigator.pushNamed(context, '/food-delivery'),
)
```

### Constructor

| Parameter | Type | Description |
|-----------|------|-------------|
| `title` | `String` | Service name (e.g. '푸드', '택시') |
| `subtitle` | `String` | Short description |
| `icon` | `IconData` | Material icon |
| `gradientColors` | `List<Color>` | 2 colors for LinearGradient (topLeft→bottomRight) |
| `onTap` | `VoidCallback` | Navigation callback |
| `badge` | `String?` | Optional badge text (e.g. '신규', '50% 할인') |

### Visual Structure

```
┌─────────────────────┐
│  [icon]         🏷️  │  ← icon in frosted circle, optional badge top-right
│                     │
│                     │  ← Background: gradient (topLeft→bottomRight)
│      Title          │     + large icon watermark bottom-right
│      Subtitle       │
└─────────────────────┘
```

### Common Gradient Palettes

| Service | Gradient Colors | Icon |
|---------|----------------|------|
| 🍔 푸드 | `#FF512F → #DD2476` (red→pink) | `Icons.restaurant` |
| 💆 마사지 | `#7C4DFF → #448AFF` (purple→blue) | `Icons.spa` |
| 🏨 호텔 | `#FF6B35 → #F7C948` (orange→yellow) | `Icons.hotel` |
| 🚕 택시 | `#00B4DB → #0083B0` (cyan→dark blue) | `Icons.directions_car` |

## FAB Injection Pattern

The main shell (`main_shell.dart`) was refactored to use a **BottomAppBar + FloatingActionButton** instead of a plain BottomNavigationBar.

### Key Changes

```dart
Scaffold(
  body: _screens[_currentIndex],
  floatingActionButton: FloatingActionButton(
    onPressed: _onPlusButtonPressed,
    backgroundColor: Colors.transparent,
    elevation: 0,
    child: Container(
      width: 60, height: 60,
      decoration: BoxDecoration(
        gradient: LinearGradient(colors: [Color(0xFFAA55FF), Color(0xFF7C4DFF)]),
        shape: BoxShape.circle,
        boxShadow: [BoxShadow(color: Colors.deepPurple.withAlpha(100), blurRadius: 12)],
      ),
      child: const Icon(Icons.add, color: Colors.white, size: 30),
    ),
  ),
  floatingActionButtonLocation: FloatingActionButtonLocation.endDocked,
  bottomNavigationBar: BottomAppBar(
    shape: const CircularNotchedRectangle(),
    notchMargin: 6,
    child: SizedBox(
      height: 60,
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceAround,
        children: [
          _navItem(0, Icons.home_rounded, '홈'),
          _navItem(1, Icons.translate_rounded, '동시통역'),
          // ... more items ...
          if (MediaQuery.of(context).size.width > 400) _navItem(5, Icons.wallet_rounded, '지갑'),
        ],
      ),
    ),
  ),
)
```

### Important Details

- **`endDocked`** — FAB sits in the BottomAppBar notch at the right side (matched user's screenshot)
- **`CircularNotchedRectangle()`** — creates the notch in the bar
- **`notchMargin: 6`** — spacing between FAB and notch edge
- **Gradient FAB** — uses `Container` with gradient decoration (not just a solid color)
- **No elevation** — `elevation: 0` + `Colors.transparent` background on the FAB itself, decoration on child

## Service Grid in Home Screen

The 2×2 service card grid is injected into `home_screen.dart` replacing the old `buildCollage` collage area.

```dart
GridView.count(
  crossAxisCount: 2,
  shrinkWrap: true,
  physics: const NeverScrollableScrollPhysics(),
  mainAxisSpacing: 12,
  crossAxisSpacing: 12,
  childAspectRatio: 0.85,
  children: [
    ServiceCard(/* food */),
    ServiceCard(/* massage */),
    ServiceCard(/* hotel */),
    ServiceCard(/* taxi */),
  ],
)
```

### Registration Checklist

When adding a new service card:

1. [ ] Create screen at `lib/screens/<service>_screen.dart` with `static const String routeName`
2. [ ] Add route to `lib/router.dart` (import + case in `generateRoute`)
3. [ ] Import screen in `lib/home_screen/screens/home_screen.dart`
4. [ ] Add `ServiceCard(...)` to the grid
5. [ ] Pick unique gradient + icon

## Plus Button BottomSheet

The FAB opens a BottomSheet with web-linkable menu items:

```dart
void _onPlusButtonPressed() {
  showModalBottomSheet(
    context: context,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
    ),
    builder: (context) => Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        _menuItem(Icons.visibility, '비전', 'https://privseai.com/vision'),
        _menuItem(Icons.info, '다낭정보', 'https://privseai.com/danang'),
      ],
    ),
  );
}

Widget _menuItem(IconData icon, String label, String url) {
  return ListTile(
    leading: Icon(icon, color: Colors.deepPurple),
    title: Text(label),
    trailing: const Icon(Icons.open_in_new, size: 18, color: Colors.grey),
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

## Files Created

| File | Purpose |
|------|---------|
| `lib/widgets/service_card.dart` | Reusable ServiceCard widget |
| `lib/screens/massage_screen.dart` | Massage placeholder screen |
| `lib/screens/hotel_screen.dart` | Hotel search/list screen |
| `lib/screens/taxi_screen.dart` | inDrive-style taxi with price negotiation |
