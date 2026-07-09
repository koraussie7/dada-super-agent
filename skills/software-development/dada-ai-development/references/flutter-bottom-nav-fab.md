# Flutter BottomAppBar + FAB Navigation Shell

## When to Use

Building the main app shell with a bottom navigation bar and a floating action button. Common in DADA-AI's `MainShell` widget.

## Pattern: BottomAppBar + endDocked FAB

This replaces the traditional `BottomNavigationBar` with a `BottomAppBar` that has a notch for a FloatingActionButton positioned at the right end.

### Key Components

```dart
Scaffold(
  // The FAB
  floatingActionButton: FloatingActionButton(
    onPressed: _onPlusButtonPressed,
    backgroundColor: Colors.transparent,
    elevation: 0,
    child: Container(
      width: 60,
      height: 60,
      decoration: BoxDecoration(
        gradient: const LinearGradient(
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
      child: const Icon(Icons.add, color: Colors.white, size: 30),
    ),
  ),
  // Position: endDocked = bottom right, set into the notch
  floatingActionButtonLocation: FloatingActionButtonLocation.endDocked,
  
  // The navigation bar with notch
  bottomNavigationBar: BottomAppBar(
    shape: const CircularNotchedRectangle(),
    notchMargin: 6,
    color: Colors.white,
    child: SizedBox(
      height: 60,
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceAround,
        children: [
          _navItem(0, Icons.home_rounded, '홈'),
          _navItem(1, Icons.translate_rounded, '동시통역'),
          _navItem(2, Icons.chat_rounded, '채팅'),
          // FAB sits between these items
          _navItem(3, Icons.casino, '럭키휠'),
          _navItem(4, Icons.travel_explore, 'AI 여행'),
        ],
      ),
    ),
  ),
)
```

### Nav Item Widget

```dart
Widget _navItem(int index, IconData icon, String label) {
  final isSelected = _currentIndex == index;
  return GestureDetector(
    onTap: () => setState(() => _currentIndex = index),
    child: Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(
          icon,
          color: isSelected ? const Color(0xFF7C4DFF) : Colors.grey,
          size: 24,
        ),
        const SizedBox(height: 2),
        Text(
          label,
          style: TextStyle(
            fontSize: 10,
            color: isSelected ? const Color(0xFF7C4DFF) : Colors.grey,
            fontWeight: isSelected ? FontWeight.w600 : FontWeight.normal,
          ),
        ),
      ],
    ),
  );
}
```

## FAB Positions

| Location | Value | Description |
|----------|-------|-------------|
| Right end, docked in notch | `FloatingActionButtonLocation.endDocked` | Sits inside BottomAppBar notch at right side |
| Center, docked in notch | `FloatingActionButtonLocation.centerDocked` | Sits in the center notch |
| Right end, floating | `FloatingActionButtonLocation.endFloat` | Floats above, not in notch |
| Center, floating | `FloatingActionButtonLocation.centerFloat` | Centered above the bar |

## Plus Button Action

The plus button typically opens a bottom sheet with menu options:

```dart
void _onPlusButtonPressed() {
  showModalBottomSheet(
    context: context,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
    ),
    builder: (context) => SafeArea(
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            // Drag handle
            Center(
              child: Container(
                width: 40, height: 4,
                decoration: const BoxDecoration(
                  color: Colors.grey,
                  borderRadius: BorderRadius.all(Radius.circular(2)),
                ),
              ),
            ),
            const SizedBox(height: 20),
            // Menu items
            _menuItem(Icons.favorite, '좋아요 목록'),
            _menuItem(Icons.share, '공유하기'),
            _menuItem(Icons.settings, '설정'),
          ],
        ),
      ),
    ),
  );
}

Widget _menuItem(IconData icon, String label) {
  return ListTile(
    leading: Icon(icon, color: Colors.deepPurple),
    title: Text(label),
    onTap: () {
      Navigator.pop(context);
      // Navigate to relevant screen
    },
  );
}
```

## Pitfalls

- **Notch alignment:** `endDocked` places the FAB between the rightmost one or two nav items. The BottomAppBar Row will have the FAB's notch occupying space. Use `MainAxisAlignment.spaceAround` to distribute items evenly.
- **Color not matching AppBar:** The `BottomAppBar`'s default color is a slightly different white than some Material themes. Set `color: Colors.white` explicitly to match.
- **FAB `elevation: 0`:** When using a custom gradient Container inside the FAB, set the FAB's `elevation: 0` and `backgroundColor: Colors.transparent`. Apply shadows via the Container's `BoxShadow` instead.
- **Android back gesture:** On Android, the bottom nav area behind the FAB is still tappable. Ensure the FAB doesn't overlap important nav labels.
