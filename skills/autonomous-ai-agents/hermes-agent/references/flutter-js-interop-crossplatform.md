# Flutter: Making `dart:js_interop` Services Build on Both Web and Native

## Problem

Flutter services that use `dart:js_interop` (for browser APIs like Web Speech API's `SpeechSynthesis`, `SpeechRecognition`) compile fine for **web** but fail on **Android/iOS** with:

```
Error: Dart library 'dart:js_interop' is not available on this platform.
```

This happens because `dart:js_interop` is only available on web — the import itself is rejected by the native Dart compiler, even if the JS interop code is never executed.

## Solution: Conditional Exports

Use Dart's **conditional exports** to swap implementations at compile time based on platform:

```
// Main entry point — file name stays the same so all imports still work
// service.dart
export 'service_web.dart'           // web: JS interop impl
  if (dart.library.io) 'service_stub.dart';  // native: stub impl
```

### File Structure Example

```
lib/services/
├── stt_service.dart          ← conditional export (keeps original name)
├── stt_service_web.dart      ← web impl (uses dart:js_interop)
├── stt_service_stub.dart     ← native impl (no JS interop)
├── tts_service.dart          ← conditional export
├── tts_service_web.dart      ← web impl
├── tts_service_stub.dart     ← native impl
├── js_helpers.dart           ← conditional export (shared helpers)
├── js_helpers_web.dart       ← web helpers (uses dart:js_interop @JS bindings)
└── js_helpers_stub.dart      ← native stubs (all return null/false)
```

### Detailed Steps

**1. Rename original file → `*_web.dart`**

Keep the original `dart:js_interop`-based implementation intact in `*_web.dart`.

**2. Create native stub file → `*_stub.dart`**

- **Same class name** and **same public API** as the web version
- Extends `ChangeNotifier` if the original did (for Provider compatibility)
- All JS-dependent methods are no-ops or return graceful error messages
- Import `package:flutter/foundation.dart` for `ChangeNotifier`
- Import `js_helpers.dart` (the conditional version) — on native, this resolves to the stub which supplies non-JS function signatures

Example stub pattern:
```dart
import 'package:flutter/foundation.dart';

class SttService extends ChangeNotifier {
  // Same public fields
  bool get isAvailable => _isAvailable;
  bool get isListening => false;

  Future<bool> initialize() async {
    _isAvailable = false;  // JS APIs don't exist on native
    return false;
  }

  Future<void> startListening({String? language}) async {
    _lastError = '음성인식은 웹에서만 지원됩니다';
    _state = SttState.error;
    notifyListeners();
  }
}
```

**3. Create conditional export file → `service.dart`**

```dart
/// Platform-adaptive STT service.
/// Web: uses browser Web Speech API via dart:js_interop.
/// Native: stub (graceful fallback).
export 'stt_service_web.dart'
  if (dart.library.io) 'stt_service_stub.dart';
```

**Conditional rules:**
- `dart.library.js_interop` → true on web (can also use absence of `dart.library.io`)
- `dart.library.io` → true on native (Android, iOS, Linux, macOS, Windows)
- Order: `export 'A.dart' if (condition) 'B.dart'` — A is the default (web), B replaces it when condition is true

### How It Works at Build Time

The Dart compiler **only compiles the selected branch** of the conditional export:
- **`flutter build web`** — compiles `service_web.dart` (with `dart:js_interop`)
- **`flutter build apk` / `flutter build ios`** — compiles `service_stub.dart` (no JS interop)

All downstream imports remain unchanged — they still `import 'service.dart'` as before.

### Template for `js_helpers_stub.dart`

When `js_helpers.dart` provides helper functions (like `jsHas()`, `jsReflectGet()`, etc.), the stub version must define the **same top-level functions** with the **same names** but without JS interop types:

```dart
/// Native stub: JS interop not available on this platform.
bool jsHas(String name) => false;
Object? jsGlobalGet(String name) => null;
bool jsReflectHas(Object target, String key) => false;
void jsReflectSet(Object target, String key, Object? value) {}
Object? jsReflectGet(Object target, String key) => null;
Object? jsCallMethod(Object obj, String method, [List<Object?>? args]) => null;
```

Note: The stub function parameter types use `Object` instead of `JSObject`/`JSAny` — this is safe since `dart:js_interop` types don't exist on native.

### Pitfalls

- **Both branches must define the same public API** — same class names, same method signatures, same constructor signatures. The compiler validates this.
- **If only one public API element differs, the build fails** with a confusing error about "ambiguous export" or "type mismatch." Always check that both files export a class with the same name and interface.
- **The original file name is now the conditional export** — any file that imported `stt_service.dart` will automatically get the right implementation. No import changes needed.
- **This replaces `kIsWeb` runtime checks** for platform-specific imports — the conditional export is a compile-time mechanism, so there's zero dead code shipped to each platform.
