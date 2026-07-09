# Telegram-Style App Redesign

Complete UI overhaul of the DADA-AI Flutter app from a KakaoTalk-inspired yellow/light theme to a **Telegram-inspired blue/white** design.

## Files Changed

| File | What Changed |
|------|-------------|
| `lib/main.dart` | Theme primary color from `#FEE500` (yellow) → `#0088cc` (Telegram blue), scaffold bg from `#F5F5F5` → `#EFF2F5`, AppBar elevation/shadow added, NavigationBar indicator updated |
| `lib/core/design_system/app_colors.dart` | Full palette refresh from dark purple to light/blue (chat bubble colors added: `chatSent`, `chatReceived`, `chatBackground`) |
| `lib/widgets/message_bubble.dart` | Bubbles: from transparent text to **rounded containers** with bg color + shadow. Sent: `#E8F4FD`, Received: white. Corner radii asymmetric (Telegram style). Timestamp + read receipt (`done_all` icon) added. |
| `lib/screens/chat_screen.dart` | AppBar: blue back arrow, blue avatar bg, thinner name/status. Input: border top (not shadow), send button solid blue (not yellow gradient). Background: `#EFF2F5`. |
| `lib/screens/chat_list_screen.dart` | Avatar bg from yellow → `#E8F4FD`, unread badge from yellow → blue with white text, title font weight/size adjusted. |

## Telegram Color Palette

```dart
// Telegram Blue (#0088cc) — primary brand color
const primary     = Color(0xFF0088cc);
const primaryLight = Color(0xFF66B8E6);
const primaryDark  = Color(0xFF006699);

// Chat backgrounds
const chatBackground = Color(0xFFEFF2F5);  // main chat bg (Telegram gray)
const chatSent       = Color(0xFFE8F4FD);  // sent bubble bg (light blue)
const chatReceived   = Color(0xFFFFFFFF);  // received bubble bg (white)

// Text hierarchy (high contrast on white/gray)
const textPrimary   = Color(0xFF111111);
const textSecondary = Color(0xFF707579);
const textMuted     = Color(0xFFA1A5A8);

// Status colors (iOS-style)
const success = Color(0xFF34C759);  // green
const warning = Color(0xFFFF9500);  // orange
const error   = Color(0xFFFF3B30);  // red
const info    = Color(0xFF5AC8FA);  // light blue
```

## Chat Bubble Structure (Telegram Pattern)

```dart
Container(
  constraints: BoxConstraints(maxWidth: screenWidth * 0.78),
  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
  decoration: BoxDecoration(
    color: isMe ? chatSent : chatReceived,
    borderRadius: BorderRadius.only(
      topLeft: const Radius.circular(16),
      topRight: const Radius.circular(16),
      bottomLeft: Radius.circular(isMe ? 16 : 4),
      bottomRight: Radius.circular(isMe ? 4 : 16),
    ),
    boxShadow: [BoxShadow(
      color: Colors.black.withValues(alpha: 0.04),
      blurRadius: 2, offset: Offset(0, 1),
    )],
  ),
  child: Column(children: [
    SelectableText(content, style: TextStyle(fontSize: 16, color: black)),
    Align(
      alignment: Alignment.bottomRight,
      child: Row(mainAxisSize: MainAxisSize.min, children: [
        Text(timestamp, style: TextStyle(fontSize: 11, color: muted)),
        if (isMe) Icon(Icons.done_all, size: 14, color: read ? blue : muted),
      ]),
    ),
  ]),
)
```

Key points:
- 78% max width (not full-width like the old design)
- Asymmetric bottom corners create the classic Telegram bubble "tail"
- Subtle shadow (2px blur, 4% opacity) gives depth without heaviness
- Read receipt icon (`done_all`) shown on sent messages
- Timestamp inside the bubble, not below it

## Chat Screen Layout

```
┌─────────────────────────────┐
│ ← 🔵 Name                   │  ← White AppBar with thin bottom border
│    ● On • Gemini            │  ← Status with green dot + model name
├─────────────────────────────┤
│                             │
│  ┌─────────────────────┐    │  ← Gray bg (#EFF2F5)
│  │ Received bubble     │    │  ← White bubble
│  └─────────────────────┘    │
│                             │
│        ┌──────────────┐     │
│        │ Sent bubble   │     │  ← Light blue bubble
│        └──────────────┘     │
│                             │
├─────────────────────────────┤
│ 📷 ┌─────────────────┐ 🔵  │  ← Input: white, thin top border, 
│     Text field...    send  │     rounded text field + solid blue send btn
└─────────────────────────────┘
```

## Navigation Bar Style

```dart
NavigationBar(
  backgroundColor: Colors.white,
  indicatorColor: Color(0xFF0088cc).withValues(alpha: 0.2),
  selectedIconTheme: IconThemeData(color: Color(0xFF0088cc)),
  // 5 tabs: Chat, Loops, Ranking, Contacts, Settings
)
```

## When to Apply This Pattern

- Redesigning any chat/social UI from yellow/purple theme to clean blue theme
- Moving from dark glassmorphism to light Material design
- Wanting a Telegram-like instant-messaging feel
- Need to make text more readable (high contrast on light backgrounds)

## Common Mistakes / Pitfalls

- ❌ `Colors.grey[250]` or `Colors.grey[350]` — these shades do NOT exist in `Colors.grey` (valid: 50, 100, 200, 300, 400, 500, 600, 700, 800, 900). Using them compiles but returns `null` at runtime.
- ❌ Shadow on input bar — Telegram uses a thin 0.5px top border, not a shadow. The old design had a heavy shadow.
- ❌ Full-width text without background — old design had transparent text-only bubbles; Telegram uses opaque containers.
- ❌ Yellow accent anywhere — replaced entirely with blue + violet accent palette.
- ⚠️ After dark → light theme switch, check ALL screens for invisible text (no `color` on `Text` widget inherits from `DefaultTextStyle` which may be light in dark mode).
