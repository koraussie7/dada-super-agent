# Bottom Nav Setting (2026-05-17 Session)

## User Preference: DADA-AI Style Bottom Nav

The deployed version must use the **DADA-AI style** bottom nav:

| # | Label | Icon | Screen |
|---|-------|------|--------|
| 0 | 🏠 홈 | `home_rounded` | HomeScreen |
| 1 | ▶️ Loops | `play_circle_filled` | LoopsDirectScreen |
| 2 | 🏨 Hotels | `hotel` | HotelsScreen |
| 3 | 👥 연락처 | `people_alt` | ContactsScreen |
| 4 | 🎁 Reward | `card_giftcard` | RewardScreen |
| 5 | ⚙️ 설정 | `settings` | SettingsScreen |

**Do NOT use the liberty-reach style** (Home/Chat/Loops/Commerce/Hotel/Settings) without user approval.

## Why Two Navs Exist

- `DADA-AI/flutter_app/lib/widgets/bottom_nav.dart` = DADA-AI style (user preference)
- `liberty-reach/flutter_app/lib/widgets/bottom_nav.dart` = liberty-reach style (was deployed by mistake)
- The tar.gz in `build_deploy.sh` extracts DADA-AI source, so the build should use DADA-AI style

## When Adding Service Cards vs Tabs

Do NOT add new bottom nav tabs. Add cards on HomeScreen instead:
- Food Delivery → card on 홈 (Home) tab
- Taxi → card on 홈 (Home) tab
- Massage → card on 홈 (Home) tab
- Hotel → card on 홈 (Home) tab (separate Hotels tab also exists)
