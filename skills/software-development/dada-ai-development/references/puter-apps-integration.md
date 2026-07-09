# Puter Apps Launcher & Subdomain Setup (2026-05-18)

## DS = Dashboard Screen = Puter App Launcher

**DS** (Dashboard Screen) is the central launcher/hub for all Puter-based web apps and Flutter screens. When the user says "DS 메뉴" or "DS 탭", they mean this launcher.

- **File**: `lib/screens/ds_screen.dart`
- **Route**: `/ds/dashboard` (registered in `main.dart` routes)
- **Access**: Planned as a bottom nav tab (see `references/bottom-nav-structure.md`); currently accessible via the animated drawer (`references/navigation-architecture.md`)
- **User preference**: Danang wants DS as a bottom nav tab with 🎛️ icon, positioned between Contacts and Reward

### What DS Screen contains
1. **Puter Apps** — Cards that open Puter-hosted web apps in new tabs:
   - Team Chat (`privseai.com/teamchat/`)
   - NEMU (`privseai.com/nemu/`)
   - Hermes Terminal (`privseai.com/hermes/`)
   - Progress Dashboard (`privseai.com/dashboard/`)
   - Blockchain Dashboard (`privseai.com/blockchain/dashboard/`)
   - Puter Desktop (`puter.privseai.com/`)
2. **Flutter Screens** — In-app navigation to Hyperspace, ISEK, AGiXT screens
3. **Server Status** — Live status indicators

## Subdomain Setup

Instead of using `puter.muhantube.com`, set up `puter.privseai.com` as the Puter subdomain:

### Caddy config (`/etc/caddy/Caddyfile`):
```
puter.privseai.com {
	tls /etc/letsencrypt/live/privseai.com/fullchain.pem /etc/letsencrypt/live/privseai.com/privkey.pem
	@api host api.puter.privseai.com
	@js host js.puter.privseai.com
	@dav host dav.puter.privseai.com
	handle @api { reverse_proxy localhost:4100 }
	handle @js { reverse_proxy localhost:4100 }
	handle @dav { reverse_proxy localhost:4100 }
	handle { reverse_proxy localhost:4100 }
	encode gzip zstd
}
```

### Puter config (`/root/puter/puter/config/config.json`):
```json
{
  "domain": "puter.privseai.com",
  "protocol": "https",
  "subdomain_offset": 3
}
```

After changing config, restart Puter: `kill <PID>` then `npx puter start`
Reload Caddy: `caddy reload --config /etc/caddy/Caddyfile`

## DS Screen (Launcher UI)

The DS (Dashboard) screen at `lib/screens/ds_screen.dart` serves as a central launcher with:

### Puter Apps (open in new browser tab)
- `priverb.com/teamchat/`
- `privseai.com/nemu/`
- `privseai.com/hermes/`
- `privseai.com/dashboard/`
- `privseai.com/blockchain/dashboard/`
- `puter.privseai.com/`

### Flutter Screens (navigate in-app)
- Hyperspace Dashboard
- ISEK Explorer
- AGiXT Agents

### Server Status
Shows live status indicators for Hyperspace, Puter, Caddy.

## URL Launching

**⚠️ CRITICAL: Do NOT use `dart:html` (`html.window.open()`)** — it causes the Flutter engine to fail silently on mobile browsers, rendering a completely blank screen with no JavaScript errors.

**Always use `url_launcher` package** (already in pubspec.yaml):
```dart
import 'package:url_launcher/url_launcher.dart';

// Open in new browser tab (web)
await launchUrl(Uri.parse(url), webOnlyWindowName: '_blank');
```

The `webOnlyWindowName: '_blank'` parameter is mandatory for web to open in a new tab instead of replacing the current tab.

## Implementation Structure
- `lib/screens/ds_screen.dart` — `Wrap` grid of Puter app cards using custom `_puterCard()` widget
- Each card: icon + label, onTap calls `launchUrl()` with the app URL
- Flutter screens listed below as `_navCard()` `ListTile`s

## Pitfalls
- `dart:html` (deprecated) causes blank screens on mobile — always use `url_launcher`
- Puter config changes need both `config.json` edit AND process restart
- Both `openclaw-gateway` PM2 process and OpenClaw gateway use same Telegram bot port 18789
