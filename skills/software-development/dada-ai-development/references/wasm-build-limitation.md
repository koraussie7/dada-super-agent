# WASM Build Limitation

**DADA-AI Flutter web CANNOT build with `--wasm` flag.** The project has transitive dependencies on `dart:html` and `dart:ffi` that the dart2wasm compiler does not support.

## Root Cause

Two sources prevent WASM compilation:

### 1. `dart:html` in ds_screen.dart

```dart
// lib/screens/ds_screen.dart:2
import 'dart:html' as html;
// Used for:
html.window.open(url, '_blank');
```

WASM compiler error:
```
Error: Dart library 'dart:html' is not available on this platform.
```

### 2. `dart:ffi` via matrix/olm packages

The `matrix` and `olm` pub.dev packages transitively import `dart:ffi` for native cryptography:

```
Error: Dart library 'dart:ffi' is not available on this platform.
package:olm/lib/src/native.dart
package:matrix/lib/src/utils/crypto/native.dart
package:ffi/lib/src/allocation.dart
```

## Fix

Build without the `--wasm` flag:

```bash
# ✅ Works — dart2js target, full package support
/opt/flutter/bin/flutter build web --release

# ❌ Fails — WASM doesn't support dart:html / dart:ffi
# /opt/flutter/bin/flutter build web --release --wasm --strip-wasm -O4
```

The dart2js output uses standard JavaScript (`main.dart.js`) and supports all the packages this project depends on. The CanvasKit renderer still loads `canvaskit.wasm` from Google's CDN at runtime for WebGL-accelerated rendering.

## Build Script

`/root/liberty-reach/build_deploy.sh` was patched (2026-05-23) to remove `--wasm` flag:

```bash
# Before (broken):
/opt/flutter/bin/flutter build web --release --wasm --strip-wasm -O4

# After (working):
/opt/flutter/bin/flutter build web --release
```

## Long-term Fix Options

If WASM becomes desirable in the future:
1. Replace `dart:html` in `ds_screen.dart` with `url_launcher` package
2. Update `matrix`/`olm` packages to versions that don't require `dart:ffi` on web
