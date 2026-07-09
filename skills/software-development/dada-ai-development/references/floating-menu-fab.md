# FAB Floating Menu (SpeedDial) — DADA Flutter App

Added to `lib/widgets/bottom_nav.dart` to provide quick-access actions from the bottom navigation bar.

## Design

A purple **+** button embedded in the nav bar row (replaces the 4th slot). On tap, it rotates 135° to **×** and reveals 4 action items above it with staggered slide-up + fade-in animation.

## Implementation

### State Variables

```dart
bool _fabExpanded = false;
late AnimationController _fabCtrl;       // 300ms duration
late Animation<double> _fabRotate;       // + button → × rotation
late Animation<Offset> _fabSlide1..4;    // staggered slide-up positions
```

### Animation Controllers

```dart
_fabCtrl = AnimationController(
  vsync: this,
  duration: const Duration(milliseconds: 300),
);
_fabRotate = Tween<double>(begin: 0.0, end: 0.375).animate(
  CurvedAnimation(parent: _fabCtrl, curve: Curves.easeOutCubic),
);
// Staggered slide-up offsets (from bottom-most to top-most)
_fabSlide4 = Offset(0, -72);    // bottom item (번역)
_fabSlide3 = Offset(0, -140);   // QR
_fabSlide2 = Offset(-72, -100); // 카메라 (diagonal)
_fabSlide1 = Offset(-100, -50); // AI 챗 (diagonal, top)
```

### Toggle

```dart
void _toggleFab() {
  if (_fabExpanded) _fabCtrl.reverse();
  else _fabCtrl.forward();
  setState(() => _fabExpanded = !_fabExpanded);
}
```

### + Button (in nav bar Row)

```dart
Transform.rotate(
  angle: _fabRotate.value * 3.14159,
  child: const Icon(Icons.add, color: Colors.white, size: 28),
)
```

- Container: 48×48, purple gradient, 16px border radius
- Shadow expands when open (`blurRadius: 16`)

### Overlay (tap to close)

```dart
if (_fabExpanded)
  GestureDetector(
    onTap: _toggleFab,
    child: Container(color: Colors.black26),
  ),
```

### Action Items (Positioned, right side)

```dart
Positioned(
  right: 20,
  bottom: _expanded ? 240 : 200,  // adjusts when nav is expanded
  child: Column(
    children: [
      _fabActionItem(Icons.chat_rounded, 'AI 챗', ..., 3),    // top
      _fabActionItem(Icons.camera_alt_rounded, '카메라', ..., 2),
      _fabActionItem(Icons.qr_code_scanner, 'QR', ..., 1),
      _fabActionItem(Icons.translate, '번역', ..., 0),        // bottom
    ],
  ),
)
```

### Action Item Widget

Each item is a `SlideTransition` wrapping a Row of [label + icon]:

```dart
Widget _fabActionItem(IconData icon, String label, Color color, Animation<Offset> slide, int index) {
  return SlideTransition(
    position: slide,
    child: AnimatedBuilder(
      animation: _fabCtrl,
      builder: (context, child) {
        final opacity = _fabCtrl.value > (0.15 * (index + 1)) ? 1.0 : 0.0;
        return Opacity(
          opacity: opacity * _fabCtrl.value,
          child: Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: GestureDetector(
              onTap: () {
                final actions = ['translate', 'qrcode', 'camera', 'ai_chat'];
                _onFabAction(actions[index]);
              },
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  // Label (dark pill)
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                    decoration: BoxDecoration(color: Colors.black87, borderRadius: BorderRadius.circular(8)),
                    child: Text(label, style: const TextStyle(color: Colors.white, fontSize: 12)),
                  ),
                  const SizedBox(width: 8),
                  // Icon (colored circle)
                  Container(
                    width: 44, height: 44,
                    decoration: BoxDecoration(
                      color: color.withValues(alpha: 0.15),
                      borderRadius: BorderRadius.circular(14),
                      border: Border.all(color: color.withValues(alpha: 0.3)),
                    ),
                    child: Icon(icon, color: color, size: 22),
                  ),
                ],
              ),
            ),
          ),
        );
      },
    ),
  );
}
```

### Action Handler

```dart
void _onFabAction(String action) {
  _fabCtrl.reverse();
  setState(() => _fabExpanded = false);
  switch (action) {
    case 'ai_chat':
      _navigateTo(6); // ContactsScreen (채팅)
      break;
    case 'camera': _navigateTo(0); break;
    case 'translate': _navigateTo(0); break;
    case 'qrcode': _navigateTo(0); break;
  }
  ScaffoldMessenger.of(context).showSnackBar(
    SnackBar(content: Text('$action 기능 준비 중'), duration: const Duration(seconds: 1)),
  );
}
```

## Nav Bar Layout

Row 1 shows 3 items + FAB:
```
[홈] [서비스] [지갑] [+]
```

Row 2 shows remaining items (Loops moved from row 1):
```
[Market] [DS] [Loops] [채팅] [블록체인] [설정]
```

The FAB is placed directly in the `Row` inside `bottomNavigationBar`, wrapped in `Expanded` for the nav items + fixed 48px for the FAB.

## Pitfalls

### FAB Items Hidden by Navigation Bar (Small Screens)

On iPhone-sized screens, the 5th FAB item (bottom-most, e.g. "동시통역/번역") can be **hidden behind the device navigation bar**. The `bottom:` offset in Positioned widgets must account for both the `bottomNavigationBar` height AND the device's safe area bottom inset.

**Fix:** Increase the Positioned `bottom:` offset:

```dart
// Before: items at bottom: 200-240
// After: add 40px clearance
Positioned(
  right: 20,
  bottom: _expanded ? 280 : 240,  // was 200 : 240, moved up 40px
  child: Column(children: [...])
)
```

**Rule of thumb:** The highest FAB position (when `_expanded`) should sit at least `bottom + totalItemHeight + safeAreaBottom` from the screen bottom edge. If items exceed 4 or the device has a large nav bar (home indicator + bottom nav), increase the offset.

### Pre-existing Voice Button Deletion

If the app originally had a **voice/mic button** in the bottom nav bar (Row 1, index 3), and the FAB `+` button replaces it, the original voice button will be lost. Users may not realize it was removed.

**Prevention:** Before editing `bottom_nav.dart`, always check git history:
```bash
git log --oneline -- bottom_nav.dart
git show <hash>:bottom_nav.dart | grep -i 'voice\|mic\|음성'
```

**Solution (if already deleted):** Restore the voice button alongside the FAB — the row should have 5 items (🏠 홈 | 📱 서비스 | 💰 지갑 | 🎤 음성 | ➕), not 4 + FAB.

## Key Animations

- **Stagger reveal:** Items appear one by one (bottom→top) using `Interval` curves with staggered start times
- **Rotation:** + icon rotates 135° to ×
- **Opacity:** Each item fades in based on its index position
- **Overlay:** Dark translucent background when open, tap to dismiss
