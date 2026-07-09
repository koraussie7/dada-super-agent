# Flutter Navigation Architecture

> Last updated: 2026-05-30 — Bottom nav redesigned to 5 tabs (홈/Loops/소셜/채팅/더보기), drawer expanded to 5 categories.

## Layout: Bottom Nav (Primary) + Animated Drawer (All Features)

The DADA-AI Flutter app uses a **hybrid navigation pattern**: the bottom bar carries the 4 most-used destinations plus a drawer trigger, while the animated drawer holds everything else organized into 5 categories.

### Guiding Principle

**Bottom nav = primary, high-frequency actions** (what the user opens 5+ times/day).
**Drawer = everything else** (secondary features, tools, settings, admin).

No feature appears in BOTH. The user knows: if it's not in the bottom bar, it's in the drawer.

### Core Bottom Nav (always visible)

| # | Label | Icon | Screen | Tap Behavior |
|---|-------|------|--------|-------------|
| 0 | 🏠 홈 | `home_rounded` | `HomeScreen` | IndexedStack |
| 1 | 🎬 Loops | `play_circle_filled` | `LoopsDirectScreen` | IndexedStack |
| 2 | 📡 소셜 | `feed_rounded` | → MastodonTimelineScreen | **PushNamed** (`/mastodon/timeline`) |
| 3 | 💬 채팅 | `chat_rounded` | `ChatListScreen` | IndexedStack |
| 4 | ≡ 더보기 | `menu_rounded` / `more_horiz_rounded` | — | **Opens drawer** |

**Key design changes (May 2026 redesign):**
- **"Market" tab removed** — moved to drawer (Dating & Services category)
- **"그룹/단톡방" tab removed** — was duplicate of 채팅, now merged
- **"소셜" tab added** — opens Mastodon timeline as a pushed route (not IndexedStack)
- **"더보기" tab added** — replaces the separate hamburger ☰ menu button; the menu button icon is now the tab itself
- **Floating AI mic button** remains centered above the nav bar as before
- The **홈 tab placeholder** (`Text("HOME WORKS")`) was replaced with the actual `HomeScreen`

**Why 소셜 uses PushNamed instead of IndexedStack:**
Mastodon timeline requires the `MastodonService` provider and has its own login state. Pushing it as a named route keeps the bottom nav tabs isolated from Mastodon's auth flow. If the user isn't logged into Mastodon, the timeline screen shows a login prompt. This pattern avoids IndexedStack trying to persist state for a screen that depends on async auth.

### Animated Drawer (`widgets/animated_drawer.dart`)

```
┌─────────────────────────────────┐
│  🔵 DADA-AI                     │  ← Gradient logo circle
│     Liberty Reach               │
│ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ │
│ ❤️ DATING & SERVICES            │  ← 6 items
│   ❤️ SparkMatch               │  → /discover
│   🍽️ Food Delivery            │  → /food/request
│   🚕 Taxi                      │  → /taxi/request
│   💆 Massage                   │  → /massage/request
│   🏨 Hotel                     │  → /hotel/request
│   🏪 Market                    │  → /shopping
│ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ │
│ 📡 SOCIAL                        │  ← 4 items
│   🆕 Mastodon 타임라인 🆕      │  → /mastodon/timeline
│   🆕 Mastodon 새 글 🆕         │  → /mastodon/post
│   🆕 Mastodon 알림 🆕          │  → /mastodon/notifications
│   👥 Contacts                  │  → /contacts
│ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ │
│ 🤖 HYPERSPACE                   │  ← 3 items
│   ❤️ AI Chat                  │  → /hyperspace/chat
│   🩷 Pod                       │  → /hyperspace/pod
│   🔷 Earnings                  │  → /hyperspace/earnings
│ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ │
│ 💰 FINANCE                      │  ← 4 items
│   🟢 Wallet                    │  → /wallet
│   🔵 Blockchain                │  → /blockchain/dashboard
│   🟡 Reward                    │  → /reward
│   🟣 Point History             │  → /point/history
│ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ │
│ ⚙️ SYSTEM                        │  ← 5 items
│   🟣 DS Dashboard              │  → /ds/dashboard
│   🟢 QR Scan                   │  → /qr/scan
│   ⚪ Settings                  │  → /settings
│   🟠 Business                  │  → /supplier/dashboard
│   🔴 Admin                     │  → /admin/point
├─────────────────────────────────┤
│ ♥ DADA-AI v0.1             </> │
└─────────────────────────────────┘
```

**5 categories (up from 3):**

| Category | Items | Purpose |
|----------|-------|---------|
| ❤️ **DATING & SERVICES** | 6 | SparkMatch, Food, Taxi, Massage, Hotel, Market |
| 📡 **SOCIAL** | 4 | Mastodon (timeline/post/notifications) + Contacts |
| 🤖 **HYPERSPACE** | 3 | AI Chat, Pod, Earnings |
| 💰 **FINANCE** | 4 | Wallet, Blockchain, Reward, Point History |
| ⚙️ **SYSTEM** | 5 | DS Dashboard, QR Scan, Settings, Business, Admin |

**Key design changes (May 2026):**
- **Width:** 82% of screen (was 78%) — fits the wider 5-category layout
- **3 categories → 5 categories:** Dating & Services (new), Social (new, Mastodon items!), Finance (split from Services)
- **22 total items** (was 12) — Mastodon added 3, dating services added 5
- **Accent colors per item** preserved
- **Stagger animation** preserved (0.05 * index delay)
- **Mastodon brand color:** `#6364FF` used for all 3 Mastodon items

### Implementation Files

| File | Role |
|------|------|
| `widgets/bottom_nav.dart` | 5-item bottom nav with floating AI mic + drawer scaffold |
| `widgets/animated_drawer.dart` | Animated drawer with DADADrawer (5 categories, 22 items) |
| `main.dart` | Provider registration + named routes for all drawer items |

### Adding a New Feature

1. Is it a top-4 most-used feature? → Add to **bottom nav** (replace or insert, max 4 + drawer trigger)
2. Is it a secondary feature? → Add to **drawer** under the appropriate category
3. Is it a new category? → Create a new `DrawerCategory` enum entry + `_categoryLabels` + `_categoryIcons`
4. Register route in `main.dart`

### DrawerItem Pattern

Each drawer item is a `_DrawerItem` with:
```dart
_DrawerItem(
  label: 'Display Name',
  icon: Icons.icon_name,
  routeName: '/route/path',
  category: DrawerCategory.categoryName,
  accentColor: const Color(0xFFHEXCODE),
)
```

### History

- **Original:** 11 items in expandable 2-row bottom nav with arrow toggle
- **Interim:** 5 bottom tabs + hamburger + 3-category drawer (Services/Hyperspace/More)
- **Current (May 2026):** 5 bottom tabs (홈/Loops/소셜/채팅/더보기) + 5-category drawer (Dating/Social/Hyperspace/Finance/System) with 22 items including Mastodon integration
