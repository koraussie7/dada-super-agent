# Bottom Navigation & Dashboard (DS)

## Current Bottom Nav Structure (7 items)

| Index | Label | Screen | Icon | Notes |
|-------|-------|--------|------|-------|
| 0 | 홈 | `HomeScreen` | `home_rounded` | Contains `HotelAuctionsCard` (moved from standalone Hotels tab) |
| 1 | Market | `MarketScreen` | `storefront` | Photo → AI analyze → P2P propagate |
| 2 | DS | `DashboardScreen` | `dashboard` | DS = Dashboard. Shows P2P peer count, connection status, peer list |
| 3 | Loops | `LoopsDirectScreen` | `play_circle_filled` | |
| 4 | 연락처 | `ContactsScreen` | `people_alt` | |
| 5 | Reward | `RewardScreen` | `card_giftcard` | |
| 6 | 설정 | `SettingsScreen` | `settings` | |

## Adding a New Menu Item

1. Import the screen in `lib/widgets/bottom_nav.dart`
2. Add to `_screens` list (widget order)
3. Add `BottomNavigationBarItem` to `items` list (same index)
4. Flutter `BottomNavigationBarType.fixed` supports 7 items without overflow

## Dashboard Screen (`lib/screens/dashboard_screen.dart`)

Focuses on P2P network status:
- **Peer count** — large number display (56px bold)
- **Connection status** — Connected/Disconnected/Connecting
- **My Peer ID** — from `P2PService.localPeerId`
- **Connected peers list** — scrollable list with green dots
- Auto-connects via `P2PService.connect('https://privseai.com')` on initState

## P2PService Provider Requirement

`P2PService` must be registered in `main.dart`'s `MultiProvider`:

```dart
ChangeNotifierProvider(create: (_) => P2PService()),
```

Access in widgets: `context.watch<P2PService>()` for reactive updates, `context.read<P2PService>()` for one-shot calls.

The service provides:
- `connectedPeers` → `List<String>` of peer IDs
- `isConnected` → `bool`
- `isConnecting` → `bool`
- `localPeerId` → `String?`
- `connect(String serverUrl)` — establishes WebSocket connection

## Hotel → Home Integration Pattern

When removing a dedicated bottom nav tab (e.g., Hotels) and moving it into the Home screen:

1. **bottom_nav.dart**: Remove the import, screen widget, and `BottomNavigationBarItem`
2. **home_screen.dart**: Convert the standalone card widget into a section within `_buildBody()`'s `Column`
3. Rename the title to clarify its new context (e.g., `Hotel` → `Hotel Auctions`)
4. Keep the same `Navigator.pushNamed` route — no backend changes needed

## User Naming Convention

- User calls Dashboard "DS" — always use "DS" as the bottom nav label, not "Dashboard"
- "DS" = "Da"sh"board" (abbreviation from the user)
