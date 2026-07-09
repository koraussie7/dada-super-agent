# Mastodon Flutter Integration Pattern

> How to embed a self-hosted Mastodon instance as a social feed inside a Flutter app. Pattern used for DADA-AI's "소셜" tab at `app.privseai.com`.

## Architecture Overview

```
┌─────────────────┐     HTTP/REST      ┌──────────────────┐     HTTP      ┌────────────────┐
│  Flutter App     │ ────────────────▶  │  DADA AI Backend  │ ──────────▶  │  Mastodon API   │
│  (app.privseai  │ ◀────────────────  │  (FastAPI)        │ ◀──────────  │  (localhost:3000│
│   .com)          │     JSON           │  localhost:8000    │     +Host     │   Docker)       │
└─────────────────┘                    └──────────────────┘     header    └────────────────┘
                                                                             privseai.com
```

**Key design decision:** Flutter NEVER calls Mastodon API directly. All requests go through the DADA AI backend, which adds the `Host: privseai.com` header. This is required because Mastodon's `HostAuthorization` middleware rejects requests without the correct `Host` header (it checks against `LOCAL_DOMAIN`).

## Components

### 1. Python Backend Bridge (`server/app/mastodon_service.py`)

Thin async wrapper over httpx that adds the `Host: privseai.com` header to every request:

```python
async def _api_call(self, method, path, token=None, params=None, json_data=None):
    headers = {"Host": "privseai.com"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    url = f"http://mastodon-web-1:3000{path}"  # Docker internal DNS
    async with httpx.AsyncClient() as client:
        resp = await client.request(method, url, headers=headers, ...)
```

**Internal vs external URL:** The backend calls `http://mastodon-web-1:3000` (Docker container name), NOT `https://privseai.com`. This bypasses Caddy and goes directly to Mastodon's web process.

### 2. Backend REST Routes (`server/app/routers/mastodon_routes.py`)

Exposes a `/api/mastodon/*` prefix for Flutter:

| Endpoint | Flutter Calls | What It Does |
|----------|--------------|--------------|
| `GET /api/mastodon/apps/register` | 1x on first launch | Registers OAuth app with Mastodon |
| `POST /api/mastodon/oauth/token` | After auth code | Exchanges code for access token |
| `GET /api/mastodon/verify` | On app start | Verifies stored token, gets account info |
| `GET /api/mastodon/timeline/{type}` | On feed view | Returns home/public/local timeline |
| `POST /api/mastodon/status` | On post | Creates a new post |
| `GET /api/mastodon/notifications` | On notifications tab | Returns notifications |

**Registration in `main.py`:**
```python
from app.routers.mastodon_routes import router as mastodon_router
app.include_router(mastodon_router)
```

### 3. Flutter Service (`services/mastodon_service.dart`)

`ChangeNotifier`-based service that:
- Loads/saves token to `SharedPreferences`
- Calls backend `/api/mastodon/*` endpoints
- Exposes `isLoggedIn`, `accountDisplayName`, `accountAvatar`
- Calls `notifyListeners()` after login/logout/account load

**Provider registration in `main.dart`:**
```dart
ChangeNotifierProvider(create: (_) {
  final svc = MastodonService();
  svc.initialize();  // loads stored token
  return svc;
}),
```

**State:**
- `_accessToken` — persisted in SharedPreferences
- `_account` — fetched on init if token exists
- `initialize()` — called once at app startup by the Provider factory

### 4. OAuth Flow

```
Flutter WebView → privseai.com/oauth/authorize → User logs in → 
  Mastodon redirects to about:blank?code=XXXX → 
  Flutter intercepts code → POST /api/mastodon/oauth/token → 
  Backend exchanges with Mastodon → access_token saved →
  Flutter navigates back to timeline screen
```

**WebView Implementation Notes:**
- Uses `webview_flutter: ^4.10.0`
- The OAuth `redirect_uri` is `urn:ietf:wg:oauth:2.0:oob` (out-of-band code)
- Flutter detects the code by intercepting page loads starting with `about:blank?code=`
- **First launch:** `GET /api/mastodon/apps/register` must be called once to get `client_id`/`client_secret`

### 5. Flutter Screens

| Screen | File | Purpose |
|--------|------|---------|
| `MastodonAuthScreen` | `screens/mastodon_auth_screen.dart` | WebView OAuth login |
| `MastodonTimelineScreen` | `screens/mastodon_timeline_screen.dart` | Home/public/local timeline feed |
| `MastodonPostScreen` | `screens/mastodon_post_screen.dart` | Write + post new status |

**TimelineScreen login state:**
- If `!isLoggedIn` → shows login prompt with "Mastodon 로그인" button
- If `isLoggedIn` → loads and displays timeline
- Login button → pushes `/mastodon/auth` route → awaits result → reloads timeline

**PostCard rendering:**
- Account avatar (CircleAvatar), display name, @acct
- HTML-stripped content (`_stripHtml` method removes `<p>`, `<br>`, etc.)
- Horizontal scrollable media attachments
- Action bar: reply count, reblog count, favorite count
- Timestamp formatting: `MM/DD HH:mm`

### 6. Bottom Nav Integration

The "소셜" tab (index 2) in `bottom_nav.dart` does NOT use IndexedStack. Instead it pushes the Mastodon timeline as a named route:

```dart
if (index == 2) {
  tapHandler = () {
    Navigator.of(context).pushNamed('/mastodon/timeline');
  };
}
```

This avoids IndexedStack trying to preserve state for a screen that depends on async auth.

### 7. Drawer Menu Items

Registered in `animated_drawer.dart` under `DrawerCategory.social`:

```dart
_DrawerItem(label: 'Mastodon 타임라인', icon: Icons.feed_rounded,
    routeName: '/mastodon/timeline', category: DrawerCategory.social,
    accentColor: const Color(0xFF6364FF)),  // Mastodon brand purple
_DrawerItem(label: 'Mastodon 새 글', icon: Icons.edit_rounded,
    routeName: '/mastodon/post', ...),
_DrawerItem(label: 'Mastodon 알림', icon: Icons.notifications_rounded,
    routeName: '/mastodon/notifications', ...),
```

### 8. Route Registration (main.dart)

```dart
'/mastodon/timeline': (_) => MastodonTimelineScreen(
    service: context.read<MastodonService>()),
'/mastodon/auth': (_) => MastodonAuthScreen(
    service: context.read<MastodonService>()),
'/mastodon/post': (_) => MastodonPostScreen(
    service: context.read<MastodonService>()),
```

## Mastodon API Key Info

| Setting | Value |
|---------|-------|
| Instance | `privseai.com` |
| API Internal | `http://mastodon-web-1:3000` |
| Local Domain | `privseai.com` |
| OAuth Scopes | `read write follow push` |
| OAuth Redirect | `urn:ietf:wg:oauth:2.0:oob` |

## Rebuild & Deploy

After code changes:
```bash
cd /root/DADA-AI/flutter_app
flutter build web
cp -r build/web/* /var/www/privseai/build/web/
```

Backend reload:
```bash
pm2 restart dada-ai-server  # or whatever PM2 process name
```

## Pitfalls

- **Host header required:** Mastodon's `HostAuthorization` middleware blocks requests without `Host: privseai.com`. The Flutter app cannot call Mastodon directly — it must go through the backend.
- **First launch needs app registration:** Before any user can log in, someone must call `GET /api/mastodon/apps/register` to create the OAuth app in Mastodon. The returned `client_id`/`client_secret` must be stored (SharedPreferences) for all subsequent OAuth flows.
- **Android/iOS WebView quirks:** `webview_flutter` requires platform-specific setup (Android: `minSdkVersion 19+`, iOS: `Info.plist` entries). For web builds (used by `app.privseai.com`), WebView works via the browser's native iframe.
- **Token expiry:** Mastodon access tokens don't expire by default (no refresh token flow), but if the user revokes access from Mastodon settings, the token becomes invalid. The `verify_credentials` call on app init detects this.
- **Not for IndexedStack:** The timeline screen should NOT be in IndexedStack because it depends on async auth state. Use PushNamed instead.
