# Chat UI Design Patterns

## Session History

### 2026-05-15 — Three iterations of chat screen fixes

The DADA-AI Flutter chat screen went through significant changes in one session:

**Iteration 1: Default Flutter appearance (dark theme)**
- Background: `Color(0xFF0D0D0D)` (near-black)
- Message bubbles: White (`Colors.white`) for AI, yellow (`Color(0xFFFEE500)`) for me
- Problem: Text in bubbles used default theme color, which in dark mode is WHITE → invisible on white bubble

**Iteration 2: Removed bubbles, kept dark theme**
- Removed all bubble backgrounds — pure text only
- Set explicit `Colors.black` / `Colors.black87` on all text
- Result: STILL invisible in browser because Flutter Web's HTML renderer applies dark-theme CSS globally, overriding per-widget `color:` settings

**Iteration 3: Switched entire app to light mode (FIX)**
- Changed `main.dart`: `brightness: Brightness.dark` → `brightness: Brightness.light`
- Updated `scaffoldBackgroundColor`, `AppBarTheme`, `NavigationBar`, `colorScheme`
- Result: Text visible ✅

### Root Cause Analysis

The critical insight: **Flutter Web's HTML renderer generates DOM elements with CSS that cascades from the Material theme**. Unlike native Flutter where widget `style.color` reliably overrides theme, the web renderer's CSS can override explicit color settings when the theme brightness is set to dark.

**The only reliable fix for invisible text in Flutter Web is switching the theme brightness to `Brightness.light`.**

Per-widget workarounds that DON'T work:
- ❌ Setting explicit `color: Colors.black` on `SelectableText`
- ❌ Removing bubble background colors
- ❌ Adding container with transparent background

### Verified Fix (`main.dart`)

```dart
// Before: text invisible
brightness: Brightness.dark,
scaffoldBackgroundColor: Color(0xFF0D0D0D),
appBarTheme: AppBarTheme(backgroundColor: Color(0xFF1A1A1A), foregroundColor: Colors.white),
colorScheme: ColorScheme.fromSeed(brightness: Brightness.dark),

// After: text visible
brightness: Brightness.light,
scaffoldBackgroundColor: Color(0xFFF5F5F5),
appBarTheme: AppBarTheme(backgroundColor: Colors.white, foregroundColor: Colors.black87),
colorScheme: ColorScheme.fromSeed(brightness: Brightness.light),
```

Also update `NavigationBar`:
```dart
// Before
backgroundColor: Color(0xFF1A1A1A),
// After
backgroundColor: Colors.white,
shadowColor: Colors.black12,
surfaceTintColor: Colors.transparent,
```

## Design Reference

### No-Bubble Chat UI (Final Design)

- No message bubble backgrounds — text only
- Text color: `Colors.black` (explicit, `fontSize: 16, height: 1.5`)
- Sender label: Yellow gradient badge (`Color(0xFFFEE500)` → `Color(0xFFFFD54F)`)
- Timestamp: `Colors.black38`
- App background: Very light grey (`Color(0xFFF5F5F5)`) — set via `scaffoldBackgroundColor`
- Input bar: White container with subtle shadow, light grey text field (`Color(0xFFF0F0F0)`, `borderRadius: 22`)
- Send button: Yellow gradient circle with shadow
- Status indicator: Green dot for online/ready, grey for offline

### Empty State

When no messages exist:
```dart
Icon(Icons.chat_bubble_outline, size: 52, color: Colors.grey[300])
Text('AI에게 질문해보세요' or '메시지를 보내보세요', ...)
```

## Common Code Patterns

### Loading state

```dart
if (message.isLoading)
  Row(
    children: [
      SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2.5, color: Color(0xFFFEE500))),
      SizedBox(width: 8),
      Text('생각 중...', style: TextStyle(fontSize: 14, color: Colors.black54)),
    ],
  )
```

### Image in message

```dart
ClipRRect(
  borderRadius: BorderRadius.circular(12),
  child: Image.memory(
    base64Decode(b64String),
    width: 200, height: 200, fit: BoxFit.cover,
    errorBuilder: (_, __, ___) => const Icon(Icons.broken_image, size: 60, color: Colors.grey),
  ),
)
```

## Color Reference

| Role | Color | Hex |
|------|-------|-----|
| Primary accent | KakaoTalk yellow | `#FEE500` |
| Gradient end | Lighter yellow | `#FFD54F` |
| App background | Light grey | `#F5F5F5` |
| Text (default) | Black | `#000000` |
| Text (secondary) | Dark grey | `black54` |
| Timestamp | Light grey | `black38` |
| Input field bg | Very light grey | `#F0F0F0` |
| AppBar/NavBar | White | `#FFFFFF` |
| Status online | Green | `#4CAF50` |
| Error/warning | Orange | `Colors.orange` |
