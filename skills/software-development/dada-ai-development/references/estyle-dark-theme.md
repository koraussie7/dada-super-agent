# E-Style Dark Theme (Privseai Loops)

## Overview
The DADA-AI Flutter app was migrated from a **Telegram-light theme** (blue `#0088cc`, white backgrounds, `Brightness.light`) to an **E-Style dark theme** inspired by the Privseai Loops platform at 185.55.240.110:8080 on 2026-05-16.

## Design Tokens (Extracted from 110 Server CSS)

The Privseai Loops platform uses **Tailwind CSS** with the following design tokens:

| Token | Hex | Tailwind Class | Usage |
|-------|-----|----------------|-------|
| Primary | `#F02C56` | — | Accent buttons, active tab, likes, heart icon |
| Primary Dark | `#D7284A` | — | Gradients, pressed states, secondary accent |
| Surface | `#0F172A` | `slate-900` | AppBar, NavBar, card backgrounds |
| Surface Light | `#1E293B` | `slate-800` | Elevated cards, inputs |
| Background | `#020617` | `slate-950` | Scaffold, page background |
| Text Primary | `#FFFFFF` | `white` | Headings, body text |
| Text Secondary | `#94A3B8` | `slate-400` | Subtitles, metadata |
| Text Muted | `#64748B` | `slate-500` | Placeholder, disabled text |
| Success | `#22C55E` | `green-500` | Success states |
| Warning | `#F59E0B` | `amber-500` | Warning states |
| Error | `#EF4444` | `red-500` | Error states |
| Info | `#3B82F6` | `blue-500` | Info states |

## Key UI Patterns

### 1. Loops Featured Card
Gradient hero card for the "hottest loop":

```dart
Container(
  height: 200,
  decoration: BoxDecoration(
    borderRadius: BorderRadius.circular(16),
    gradient: LinearGradient(
      begin: Alignment.topLeft, end: Alignment.bottomRight,
      colors: [
        AppColors.primary.withValues(alpha: 0.3),
        AppColors.primaryDark.withValues(alpha: 0.5),
        AppColors.background,
      ],
    ),
    border: Border.all(color: AppColors.primary.withValues(alpha: 0.2)),
    boxShadow: [BoxShadow(
      color: AppColors.primary.withValues(alpha: 0.15),
      blurRadius: 24, offset: const Offset(0, 8),
    )],
  ),
  child: Stack(
    children: [
      // Bottom gradient overlay for text readability
      Container(decoration: BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topCenter, end: Alignment.bottomCenter,
          colors: [Colors.transparent, Colors.black.withValues(alpha: 0.7)],
        ),
      )),
      // Content: flame icon + "지금 가장 핫한 Loop" + title
      Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisAlignment: MainAxisAlignment.end,
          children: [
            Row(children: [
              Icon(Icons.local_fire_department, color: Color(0xFFFF6B35), size: 18),
              SizedBox(width: 6),
              Text('지금 가장 핫한 Loop', style: AppTextStyles.labelLarge(color: Color(0xFFFF6B35))),
            ]),
            SizedBox(height: 8),
            Text('Liberty Reach AI', style: AppTextStyles.headlineMedium(color: Colors.white)),
            SizedBox(height: 4),
            Text('AI P2P 탈중앙 메신저', style: AppTextStyles.bodyMedium()),
          ],
        ),
      ),
    ],
  ),
)
```

### 2. Loop Video Card (Dark)
Each loop video in the feed:

```dart
Container(
  decoration: BoxDecoration(
    color: Color(0xFF1E293B),  // slate-800
    borderRadius: BorderRadius.circular(16),
    border: Border.all(color: Colors.white.withValues(alpha: 0.06)),
    boxShadow: [BoxShadow(
      color: Colors.black.withValues(alpha: 0.3),
      blurRadius: 12, offset: const Offset(0, 4),
    )],
  ),
  // Clip video to top rounded corners
  // Info strip below: title, creator, views, reward points
)
```

### 3. DADA-AI AppBar
Instead of "Loops", the app bar shows **"DADA-AI"** with a fire icon and search button:

```dart
AppBar(
  backgroundColor: Color(0xFF0F172A),  // slate-900
  title: Row(children: [
    Icon(Icons.local_fire_department, color: Color(0xFFF02C56), size: 22),
    SizedBox(width: 8),
    Text('DADA-AI', style: TextStyle(
      color: Colors.white, fontSize: 20, fontWeight: FontWeight.w700,
    )),
  ]),
  actions: [
    IconButton(icon: Icon(Icons.search, color: Color(0xFF94A3B8))),
  ],
)
```

### 4. Bottom Navigation Bar (Dark)
```dart
NavigationBar(
  backgroundColor: Color(0xFF0F172A),
  indicatorColor: Color(0xFFF02C56).withValues(alpha: 0.2),
  destinations: [
    NavigationDestination(
      icon: Icon(Icons.chat_outlined, color: Color(0xFF64748B)),
      selectedIcon: Icon(Icons.chat, color: Color(0xFFF02C56)),
      label: 'Chat',
    ),
    // ... etc
  ],
)
```

## Source Reference Files

| File | Changes |
|------|---------|
| `lib/core/design_system/app_colors.dart` | Full palette rewrite — dark slate bg + pink accent |
| `lib/main.dart` | `Brightness.dark`, new NavBar theme, pink primary color |
| `lib/screens/loops_screen.dart` | Redesigned with featured card, dark card containers |
| `lib/core/design_system/app_text_styles.dart` | Updated signatures for color flexibility |

## Deployment Note

Flutter build outputs to `<project>/flutter_app/build/web/`, but Caddy serves from `/var/www/privseai/build/web/`. After every build:
```bash
cp -r /root/DADA-AI/flutter_app/build/web/* /var/www/privseai/build/web/
caddy reload --config /etc/caddy/Caddyfile
```
