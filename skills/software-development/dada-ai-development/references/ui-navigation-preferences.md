# DADA-AI UI Navigation Preferences

## Bottom Navigation
- **Keep it minimal**: Danang prefers 7 or fewer bottom nav tabs. When new features are integrated (Hyperspace, ISEK, AGiXT), don't add them as individual tabs.
- **DS Launcher pattern**: Instead of flooding the bottom nav, create a DS (Dashboard) screen accessed via a single "🎛️ DS" tab. Inside DS:
  - Puter apps (Team Chat, Terminal, Dashboard, Blockchain, NEMU) → open in new browser tab via `url_launcher`
  - Flutter screens (Hyperspace, ISEK, AGiXT) → navigate via `Navigator.push()`
  - Server status section (Hyperspace, Puter, Caddy)
- **Current nav order (2026-05-19)**: Home → Market → Loops → 연락처 → [🎛️ DS — pending] → Reward → 설정
- **Hotels tab replaced** by Market (photo-based P2P marketplace). Hotel moved to Home screen as "Hotel Auctions" card.

## URL Launching in Flutter Web
- **⚠️ DO NOT use `dart:html`** (`html.window.open()`) — causes blank white screen on mobile browsers with zero JavaScript errors. Flutter engine fails to initialize silently.
- **Always use `url_launcher`** package (already in pubspec.yaml):
  ```dart
  import 'package:url_launcher/url_launcher.dart';
  await launchUrl(Uri.parse(url), webOnlyWindowName: '_blank');
  ```
- `webOnlyWindowName: '_blank'` is MANDATORY for web — opens in new tab instead of replacing current tab

## Puter vs Flutter decision
- If Puter's desktop GUI doesn't render well on mobile (JS bundle fails, blank page), provide direct per-app links in the DS screen as fallback
- Puter apps served at `privseai.com/<app-name>/` can be opened directly without going through Puter desktop
- Puter subdomain: `puter.privseai.com` (Caddy: `puter.privseai.com` with `@api/js/dav` subdomain rules proxying `localhost:4100`)

## Implementation
- `lib/screens/ds_screen.dart` — `Wrap` grid of Puter app cards + `ListTile` list of Flutter screens + server status Card
- `lib/screens/liberty_market_screen.dart` — InDriver-style integrated auction map + orders split layout
