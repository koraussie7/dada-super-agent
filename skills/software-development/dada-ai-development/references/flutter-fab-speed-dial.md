# FAB Speed Dial (Floating Action Button)

## When to use
Adding a quick-action FAB menu to a Flutter app's bottom navigation. The `+` button expands into a vertical list of shortcut actions.

## Architecture

Two independent `AnimationController`s on a single `SingleTickerProviderStateMixin`:
1. `_animCtrl` — Nav bar expand/collapse (original)
2. `_fabCtrl` — FAB speed dial expansion

## Core Implementation

### State Setup
```dart
bool _fabExpanded = false;
late AnimationController _fabCtrl;
late Animation<double> _fabRotate;
late Animation<Offset> _fabSlide1; // one per menu item
```

### Animation Initialization
```dart
_fabCtrl = AnimationController(vsync: this, duration: Duration(milliseconds: 300));

// Rotate + → × (135°)
_fabRotate = Tween<double>(begin: 0.0, end: 0.375).animate(
  CurvedAnimation(parent: _fabCtrl, curve: Curves.easeOutCubic),
);

// Staggered slide-up per item (Interval offsets each item's start time)
_fabSlide1 = Tween<Offset>(begin: Offset(0,0), end: Offset(0,-72)).animate(
  CurvedAnimation(parent: _fabCtrl, curve: Interval(0.0, 0.2, curve: Curves.easeOutCubic)),
);
_fabSlide2 = Tween<Offset>(begin: Offset(0,0), end: Offset(0,-136)).animate(
  CurvedAnimation(parent: _fabCtrl, curve: Interval(0.1, 0.35, curve: Curves.easeOutCubic)),
);
// ... more items
```

### Toggle Handler
```dart
void _toggleFab() {
  _fabExpanded ? _fabCtrl.reverse() : _fabCtrl.forward();
  setState(() => _fabExpanded = !_fabExpanded);
}
```

### Body Layout (inside Scaffold's `body`)
```dart
Scaffold(
  body: Stack(
    children: [
      IndexedStack(index: _currentIndex, children: _screens),
      // Overlay — tap outside to close
      if (_fabExpanded)
        GestureDetector(
          onTap: _toggleFab,
          child: Container(color: Colors.black26),
        ),
      // Menu items — Positioned bottom-right
      Positioned(
        right: 20,
        bottom: _expanded ? 320 : 280,  // ⚠️ adjust for nav bar — see Pitfalls
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.end,
          children: [
            _fabActionItem(icon, label, color, slide, index), // bottom item
            // ... more items
            _fabActionItem(icon, label, color, slide, index), // top item
          ],
        ),
      ),
    ],
  ),
  bottomNavigationBar: /* ... FAB button embedded in nav bar Row */,
)
```

### FAB Action Item Widget
```dart
Widget _fabActionItem(IconData icon, String label, Color color, Animation<Offset> slide, int index) {
  return SlideTransition(
    position: slide,
    child: AnimatedBuilder(
      animation: _fabCtrl,
      builder: (context, child) {
        final opacity = _fabCtrl.value > (0.12 * (index + 1)) ? 1.0 : 0.0;
        return Opacity(
          opacity: opacity * _fabCtrl.value,
          child: Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: GestureDetector(
              onTap: () => _onFabAction(actions[index]),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  // Label
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                    decoration: BoxDecoration(color: Colors.black87, borderRadius: BorderRadius.circular(8)),
                    child: Text(label, style: const TextStyle(color: Colors.white, fontSize: 12)),
                  ),
                  const SizedBox(width: 8),
                  // Icon circle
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

### FAB Button in Nav Bar
Place the FAB button at the right end of the first row of the bottom nav:
```dart
Row(
  children: [
    Expanded(child: _buildNavRow(_row1Indices)),
    Padding(
      padding: const EdgeInsets.only(right: 4),
      child: GestureDetector(
        onTap: _toggleFab,
        child: AnimatedBuilder(
          animation: _fabCtrl,
          builder: (context, child) {
            return Container(
              width: 48, height: 48,
              decoration: BoxDecoration(
                gradient: const LinearGradient(colors: [Color(0xFF7C3AED), Color(0xFF9333EA)]),
                borderRadius: BorderRadius.circular(16),
              ),
              child: Transform.rotate(
                angle: _fabRotate.value * 3.14159, // rotate + to ×
                child: const Icon(Icons.add, color: Colors.white, size: 28),
              ),
            );
          },
        ),
      ),
    ),
  ],
)
```

## Routing After Action
When routing from a FAB action:
- If the target is an IndexedStack screen → use `_navigateTo(index)`
- If the target is an external screen → use `Navigator.push(context, MaterialPageRoute(...))`
- ALWAYS check class constructors for required parameters before calling them
- ALWAYS verify exact class names (Dart is case-sensitive)

```dart
void _onFabAction(String action) {
  _fabCtrl.reverse();
  setState(() => _fabExpanded = false);
  switch (action) {
    case 'ai_chat':
      _navigateTo(6); // ← safer than Navigator.push for IndexedStack screens
      break;
    case 'camera':
      _pickImage();
      break;
    case 'qrcode':
      Navigator.push(context, MaterialPageRoute(builder: (_) => const QRScanScreen()));
      break;
    case 'translate':
      Navigator.push(context, MaterialPageRoute(builder: (_) => const AIVoiceScreen()));
      break;
    case 'lucky_wheel':
      _navigateTo(2); // IndexedStack screen
      break;
  }
}
```

## Critical Pitfalls (from real failures)

### 1. FAB Items Clipped Behind Nav Bar 🔴
**Symptom:** FAB menu items at the bottom of the Column are hidden behind the bottom navigation bar, especially on smaller screens (iPhone SE: 640×1136).
**Cause:** `Positioned(bottom: 240)` places the Column 240px from the bottom, but 5 items × 52px = 260px total — the bottom items extend below the visible body area.
**Fix:** Increase the offset to `bottom: _expanded ? 320 : 280`. Always test on the smallest target device.

### 2. Existing Nav Features Accidentally Removed 🔴
**Symptom:** User reports "the voice button is gone" or "a menu item disappeared".
**Cause:** When adding a FAB to the nav bar row, existing items were removed to make space. The original app had a voice/mic button already.
**Fix:** Before modifying the nav row layout, check `git log --oneline` for commit messages mentioning "음성", "하단", "네비", "bottom", "nav". Also inspect ALL nav-related source files.

### 3. Wrong Screen Class Names 🔴
**Symptom:** `flutter analyze` errors: `'QrScanScreen' isn't a class` or `'AiVoiceScreen' isn't a type`.
**Cause:** Dart class names are case-sensitive. The file `qr_scan_screen.dart` exports `QRScanScreen` (not `QrScanScreen`). `ai_voice_screen.dart` exports `AIVoiceScreen` (not `AiVoiceScreen`).
**Fix:** Always grep for `class XxxScreen` in the target file before importing.

### 4. Required Constructor Parameters 🔴
**Symptom:** Compiler error: `The named parameter 'peerId' is required`.
**Cause:** `ChatScreen` requires `peerId` and `peerName` params. You can't do `const ChatScreen()` without them.
**Fix:** For IndexedStack screens, use `_navigateTo(index)` instead of `Navigator.push`. For external screens, check the constructor first.

### 5. Stagger Animation Interval Overlap 🔴
Ensure `Interval` values across all items don't exceed 1.0 total. Space each ~0.15-0.2 range:
```dart
_fabSlide1 = Interval(0.0, 0.2, ...);  // first item
_fabSlide2 = Interval(0.15, 0.35, ...); // second
_fabSlide3 = Interval(0.3, 0.5, ...);   // third
// etc.
```

### 6. Bottom Offset vs Nav Bar Height 🔴
The `bottom:` value in `Positioned` is relative to the `Stack` (which is the `Scaffold`'s `body`, NOT including the `bottomNavigationBar`). The offset must be:
- Large enough so the items don't overlap the nav bar
- Adjusted when the nav bar expands (`_expanded` state changes nav bar height by ~100px)
- May need `MediaQuery.of(context).padding.bottom` for devices with home indicator

## Codebase Audit Checklist (before modifying navigation)

- [ ] Run `git log --oneline` and scan for nav-related commits (음성, 하단, 네비, bottom, nav, floating)
- [ ] Check all screen files' `class XxxScreen` names for exact casing
- [ ] Check all screen constructors for required parameters
- [ ] Read the existing navigation widget file fully before editing
- [ ] Run `flutter analyze` after every change
- [ ] Test on smallest target screen size (e.g. iPhone SE: 640×1136)

## Current FAB Items (DADA)
| Position | Label | Icon | Color | Route |
|----------|-------|------|-------|-------|
| Bottom | QR | qr_code_scanner | teal | QRScanScreen |
| 2nd | 카메라 | camera_alt | orange | ImagePicker |
| 3rd | AI 챗 | chat | deepPurpleAccent | ContactsScreen (index 6) |
| 4th | 동시통역 | translate | blue | AIVoiceScreen |
| Top | 럭키휠 | card_giftcard | pink | RewardScreen (index 2) |

## Also in Nav Bar

| Slot | Item | Type |
|------|------|------|
| Row 1, slot 4 | 🎤 음성 | IndexedStack item (index 3) |
| Row 1, slot 5 | ➕ | FAB trigger (this widget) |
