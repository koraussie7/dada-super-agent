# Flutter Mobile — Cross-Platform Development (iOS/Android)

## Video Player: iOS vs Android

### FittedBox + BoxFit.cover Blanks Video on iOS
Use `AspectRatio` instead of `FittedBox`:
```dart
// ✅ CORRECT — iOS compatible
Center(
  child: AspectRatio(
    aspectRatio: controller.value.size.width > 0 && controller.value.size.height > 0
        ? controller.value.size.width / controller.value.size.height
        : 16 / 9,
    child: Chewie(controller: chewieController),
  ),
)
```

### iOS Auto-Play
Chewie's `autoPlay: true` does not always trigger playback on iOS. Call `controller.play()` explicitly.

### iOS HTTP/HTTPS Restriction
iOS blocks non-HTTPS video URLs by default. Add App Transport Security exception in Info.plist or use HTTPS.

### Server-Side: iOS Video Streaming Requirements
iOS requires `Accept-Ranges: bytes` and `Content-Type: video/mp4` headers.

## Platform Detection
Use `defaultTargetPlatform` instead of `dart:io` `Platform` for cross-platform code.

## Color API Compatibility
| Flutter Version | Use |
|----------------|-----|
| 3.27+ | `color.withValues(alpha: 0.5)` |
| 3.22 and below | `color.withOpacity(0.5)` |

## Video Format Compatibility
Serve **H.264 MP4** for widest cross-platform support. iOS cannot play VP8/VP9/WebM.

## Web-Only APIs — Conditional Exports
`dart:js_interop` is web-only. Use conditional exports (`export '...' if (dart.library.io) '...'`) to provide native stubs.

## Android SDK Setup for Flutter (Ubuntu)
```bash
curl -fsSL https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip -o /opt/cmdline-tools.zip
export ANDROID_HOME=/opt/android-sdk
sdkmanager "platforms;android-36" "build-tools;36.0.0" "platform-tools"
flutter config --android-sdk /opt/android-sdk
```

## Video Player Widget Consolidation Pattern
Consolidate 3+ separate video player widgets into one configurable `UnifiedVideoPlayer` with an enum for display modes (inline, card, fullscreen).

## Known Pitfalls
- Chewie `showControls: false` on iOS can cause video layer initialization issues
- Always `_disposePlayer()` before recreating controllers on retry
