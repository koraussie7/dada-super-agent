# Flutter Web Caching & Loading Optimization (2026-05-14)

## Context
The Flutter Web app (DADA-AI / Liberty Reach, served at privseai.com) was loading **too slowly** even after Cloudflare cache was cleared. Build was already rebuilt with WASM mode (`flutter build web` → dual dart2wasm + dart2js). 

## Symptoms
- First load: 10-30s white/blank page before app renders
- Loading screen appeared but stale/no feedback on what's happening
- Even after multiple refreshes, loading remained slow
- Cloudflare showed `cf-cache-status: DYNAMIC` for all assets (no edge caching)

## Root Causes
1. **No Cache-Control headers** from Caddy → Cloudflare treated everything as dynamic and never cached at edge
2. **Build included unnecessary files**: NOTICES (1.4MB), debug symbols (5MB), chromium variant (5.5MB), WIMP variant (5MB)
3. **No preload hints** — browser discovered WASM files late
4. **Loading screen** provided no progressive feedback on download progress
5. **main.dart.wasm** (2.4MB) + **skwasm.wasm** (3.4MB) = 5.8MB uncompressed payload required for first render

## Changes Made

### 1. Caddy Cache-Control Headers (`/etc/caddy/Caddyfile`)
- **`header /` matches ALL paths** — must use `header @root { path / }` (named matcher) instead
- Immutable assets (assets/*, canvaskit/*, icons/*): `public, max-age=31536000, immutable` (1 year)
- Main app files (main.dart.*, flutter_bootstrap.js): `public, max-age=86400` (1 day)
- HTML/metadata (index.html, version.json, flutter_service_worker.js): `no-cache, must-revalidate`
- Favicon: `public, max-age=604800` (1 week)
- Security headers kept as common block (no Cache-Control there)
- Compress: `encode gzip zstd`

### 2. Build Cleanup (post-build, web root: `/var/www/privseai/build/web/`)
- **Removed** `assets/NOTICES` (1.4MB) — license data, safe to delete
- **Removed** `canvaskit/*.symbols` (~5MB total) — debug symbols
- **Removed** `canvaskit/chromium/` (5.5MB) — Chrome extension variant
- **Removed** `canvaskit/wimp.*` (~5MB) — Windows IME variant
- **Kept:** `canvaskit.wasm` (canvaskit fallback), `skwasm.wasm` (WASM mode), `skwasm_heavy.wasm` (old browser fallback)
- **After cleanup:** total build ~21MB (down from ~50MB)

### 3. Loading Screen (`/var/www/privseai/build/web/index.html`)
- Progressive status messages via `setTimeout`:
  - 0s: "앱 로딩 중..."
  - 2s: "앱 엔진 초기화 중..."
  - 5s: "WASM 모듈 다운로드 중..."
  - 12s: "거의 다 됐어요..."
- Added hint: "최초 로딩 시 약 10~20초 소요될 수 있습니다"
- Added version badge (v0.1.0)

### 4. Preload Hints (`index.html <head>`)
```html
<link rel="preload" href="main.dart.wasm" as="fetch" type="application/wasm" crossorigin="anonymous">
<link rel="preload" href="main.dart.mjs" as="script" crossorigin="anonymous">
<link rel="preconnect" href="https://privseai.com">
```

## File Size Reference (via Cloudflare)

### WASM mode (Chrome/Edge — auto-selected)
| File | Disk | Cloudflare gzip |
|------|------|----------------|
| `main.dart.wasm` | 2.4MB | **942KB** |
| `canvaskit/skwasm.wasm` | 3.4MB | **1.6MB** |
| `main.dart.mjs` | 38KB | **9KB** |
| `flutter_bootstrap.js` | ~10KB | ~3KB |
| **WASM mode total** | **~5.8MB** | **~2.5MB** |

### Canvaskit fallback (Firefox/Safari)
| File | Disk | Cloudflare gzip |
|------|------|----------------|
| `main.dart.js` | 2.8MB | **786KB** |
| `canvaskit/canvaskit.wasm` | 6.9MB | **3.0MB** |
| **Fallback total** | **~9.7MB** | **~3.8MB** |

## Cloudflare SSL Mode
The domain privseai.com uses Cloudflare proxy (DNS: 104.21.81.216, 172.67.165.56). Cloudflare terminates TLS at edge with its own Let's Encrypt certificate. Connection from Cloudflare → origin is HTTP (port 80 on privseai). Caddy redirects HTTP→HTTPS (308) which works through Cloudflare Flexible SSL mode.

## Cache Status Through Cloudflare (after Caddyfile update)
After proper Cache-Control headers, Cloudflare transitions from DYNAMIC to HIT:

| Path | Cache-Control | Expected cf-cache-status |
|------|--------------|-------------------------|
| `/` (root) | `no-cache, must-revalidate` | DYNAMIC (OK—HTML never cached at edge) |
| `/main.dart.wasm` | `public, max-age=86400` | MISS → HIT on next visit |
| `/assets/*` | `public, max-age=31536000, immutable` | MISS → HIT |
| `/canvaskit/skwasm.wasm` | `public, max-age=31536000, immutable` | MISS → HIT |
| `/version.json` | `no-cache, must-revalidate` | DYNAMIC |

**Interpretation:**
| Status | Meaning |
|--------|---------|
| `MISS` | First visit — will cache at edge |
| `HIT` | Served from Cloudflare edge (fast) |
| `DYNAMIC` | No cache — fix: add Cache-Control header with max-age > 0 |

## Flutter SDK Build Verification
- Flutter SDK: `/opt/flutter/bin/flutter` (v3.41.9, Dart 3.11.5)
- Build command: `flutter build web --wasm`
- **Verified:** `--strip-wasm` and `--tree-shake-icons` produce **identical WASM output** — release mode applies these by default
- Build output: identical diff (`diff` confirms zero difference between builds with/without flags)

## Remaining Work
- **Flutter source optimization**: Remove `flutter_rust_bridge` from pubspec.yaml (commented out in code, placeholder web bindings), `video_player`+`chewie`, `path_provider` — could reduce WASM 30-50%
- **Cloudflare Cache Rules**: Consider creating Cloudflare cache rule (orange cloud UI) to override cache behavior for *.wasm with longer TTL
- **Brotli pre-compression**: Serve `.br` files directly from Caddy (requires pre-compressed brotli files on disk)
- **App-level loading**: Add Flutter-native splash screen inside the app for transition from loading to app ready

## Caddy Commands
```bash
# Reload config
caddy reload --config /etc/caddy/Caddyfile

# Validate config  
caddy validate --config /etc/caddy/Caddyfile

# Check headers
curl -sI --resolve privseai.com:443:104.21.81.216 \
  https://privseai.com/main.dart.wasm 2>&1 | grep -i "cache-control\|cf-cache-status"
```
