# Flutter Web — Build, Deploy & Troubleshoot

## Dart 3.12+ Const Strictness
Newer Dart SDKs enforce stricter const requirements. Builds fail with `Cannot invoke a non-'const' constructor`. Common fixes:
| Pattern | Fix |
|---------|-----|
| `const MainApp(currentPage: 0)` | Make fields `final` or remove `const` |
| `const Text('')` in non-const context | Remove `const` |

## CSP for Flutter Web
Content Security Policy needs specific allowances:
```caddy
header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-eval'; worker-src 'self' blob:; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data: https:; connect-src 'self' https:; font-src 'self' data:;"
```
Without `worker-src 'self' blob:`, CanvasKit mode fails.

## Caddy Reverse Proxy
### SPA Fallback (required for Flutter Web routing)
```
@not_file { not file }
handle @not_file {
    rewrite * /app/index.html
    file_server
}
```
Without this, direct navigation to `/app/send-money` 404s.

### API Path Prefix Stripping
```
handle /api/* {
    uri strip_prefix /api
    reverse_proxy localhost:8000
}
```

## Riverpod State Management
- Use `ref.watch(provider)` in widgets, `ref.read(provider)` in callbacks
- `AsyncValue` for async operations (loading/error/data pattern)
- `family` modifier for parameterized providers

## Map Integration (flutter_map + maplibre_gl)
- flutter_map 0.6.x for basic maps
- maplibre_gl 0.26.1 for native map tiles
- CRITICAL: Never use `Image.asset()` or `AssetImage()` in Flutter Web — use `NetworkImage()` with full URL
- Map tiles need a tile server URL like `https://tile.openstreetmap.org/{z}/{x}/{y}.png`

## Flutter Web + Android Conditional Exports
`dart:js_interop` is web-only. Use conditional exports:
```dart
// dispatcher file
export 'service_web.dart'
  if (dart.library.io) 'service_stub.dart';
```

## Build & Deploy
```bash
# Build
flutter build web --release --no-tree-shake-icons

# Sync to web server
rsync -avz --delete build/web/ /var/www/app/

# Or deploy to Caddy server dir
cp -r build/web/* /var/www/app/
```
