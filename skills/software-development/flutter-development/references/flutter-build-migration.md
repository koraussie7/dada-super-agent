# Flutter Build Migration Reference

## Version compatibility table for a successful upgrade path

This is a known-good upgrade for a Flutter 2.x/3.0 era project to build with Flutter 3.32.5.

### Target versions (verified working)

| Component | Old version | New version |
|---|---|---|
| Flutter SDK | 2.x / 3.0 | 3.32.5 |
| Gradle | 7.5 | 8.10.2 |
| AGP | 7.2.0 | 8.7.3 |
| Kotlin | 1.7.10 | 2.0.21 |
| google-services | 4.3.15 | 4.4.2 |
| Java | 11 (temurin-23-jre) | 17 (openjdk-17) |
| NDK | flutter.ndkVersion | 27.0.12077973 |

### SDK constraint

Old: `sdk: ">=2.19.4 <3.0.0"` — must change to `>=3.0.0 <4.0.0` for Dart 3 compatibility.
Many transitive packages (win32 5.x, intl 0.19+) require Dart 3.

### Dependency changes

| Package | Old constraint | New constraint | Reason |
|---|---|---|---|
| awesome_notifications | ^0.6.19 | (remove if broken) | Flutter 3.32+ removed PluginRegistrantCallback — no compatible awesome_notifications version exists. Remove and stub the notification class. |
| intl | ^0.18.0 | ^0.19.0 | Required by awesome_notifications 0.9.x |
| win32 (transitive) | 4.1.4 | ^5.15.0 (direct) | Dart 3.5+ removed UnmodifiableUint8ListView. win32 5.0.x—5.5.x still use it; need >=5.13.0 which requires SDK ^3.7.0 |
| shared_preferences | ^2.0.18 | (upgrade via --major-versions) | Old 2.1.x uses v1 embedding removed in Flutter 3.32+ |
| internet_connection_checker | ^1.0.0 | (upgrade via --major-versions) | 1.x has default constructor; 3.x uses `createInstance()` singleton |

### Files to edit

1. `android/gradle/wrapper/gradle-wrapper.properties` — Gradle 8.10.2
2. `android/build.gradle` — AGP 8.7.3, Kotlin 2.0.21, google-services 4.4.2
3. `android/settings.gradle` — Replace with declarative plugin block format (pluginManagement + plugins block)
4. `android/app/build.gradle` — namespace, compileSdk 34, Java 17, buildConfig true, flutter-gradle-plugin, ndkVersion
5. `android/app/src/main/AndroidManifest.xml` — **Remove `package="..."` attribute** from `<manifest>` (AGP 8.x uses namespace from build.gradle instead)
6. `android/app/src/debug/AndroidManifest.xml` — Same: remove `package="..."` 
7. `android/app/src/profile/AndroidManifest.xml` — Same: remove `package="..."`
8. `lib/firebase_options.dart` — Create if missing (manual from google-services.json)
9. `android/gradle.properties` — Increase `org.gradle.jvmargs=-Xmx4G` (was 1536M) for Jetifier heap issues
10. `pubspec.yaml` — Update `environment.sdk` to `">=3.0.0 <4.0.0"`

### Package removal (broken plugins)

**awesome_notifications:** Flutter 3.32+ removed `PluginRegistrantCallback` and `FlutterMain`. All awesome_notifications versions up to 0.11.0 still use these. Fix: remove the package, remove imports, and stub the custom_notifications.dart class:

```dart
// Before (broken):
import 'package:awesome_notifications/awesome_notifications.dart';
class CustomNotifications {
  initInfo() {
    AwesomeNotifications().initialize(/* ... */);
    FirebaseMessaging.onMessage.listen(...);
  }
}

// After (working without awesome_notifications):
class CustomNotifications {
  initInfo() {
    FirebaseMessaging.onMessage.listen((RemoteMessage message) async {
      print('onMessage: ${message.notification?.title}/${message.notification?.body}');
    });
  }
}
```

### Common errors and their fixes

| Error | Fix |
|---|---|
| `Unsupported class file major version 67` | Upgrade Gradle to 8.10+ OR use JDK 17 |
| `Namespace not specified` | Add `namespace "com.your.app.id"` to app/build.gradle |
| `Setting namespace via package attribute no longer supported` | Remove `package="..."` from ALL three AndroidManifest.xml files (main, debug, profile) |
| `Overlay manifest:package attribute declared at AndroidManifest.xml does not match module's namespace` | Same as above — remove package from debug/profile manifests |
| `BuildConfig fields disabled` | Add `buildFeatures { buildConfig true }` to app/build.gradle |
| `app_plugin_loader Gradle plugin imperatively` | Rewrite settings.gradle with declarative plugin blocks |
| `UnmodifiableUint8ListView not found` | Upgrade win32 to 5.13+ AND update SDK constraint to >=3.0.0 |
| `Flutter Gradle plugin not found` | Add `includeBuild("$flutterSdkPath/packages/flutter_tools/gradle")` to pluginManagement in settings.gradle |
| `Toolchain JRE does not provide JAVA_COMPILER` | Set JAVA_HOME to JDK (not JRE): `export JAVA_HOME="/usr/lib/jvm/java-17-openjdk-amd64"` |
| `Execution failed for JetifyTransform: Java heap space` | Increase `org.gradle.jvmargs=-Xmx4G` in gradle.properties |
| `Cannot find symbol: PluginRegistrantCallback` or `FlutterMain` | Plugin uses v1 embedding removed in Flutter 3.32+. Remove or replace the plugin. |
| `InternetConnectionChecker` constructor not found | Version 3.x uses `InternetConnectionChecker.createInstance()` instead of `InternetConnectionChecker()` |
| `TargetPlatform.fuchsia` not exhaustively matched | Add `case TargetPlatform.fuchsia:` to any switch on defaultTargetPlatform |
| `const MainApp(currentPage: 0)` not const | Make fields `final` in the StatefulWidget, or remove `const` keyword |
| `The type 'TargetPlatform' is not exhaustively matched` | Add `case TargetPlatform.fuchsia:` to the switch statement |

### Flutter compilation errors (Dart level)

| Error | Fix |
|---|---|
| `UnmodifiableUint8ListView not found` in win32 | Upgrade win32 to >=5.13.0 AND update SDK constraint to >=3.0.0 |
| `InternetConnectionChecker` constructor not found | Version 3.x uses `InternetConnectionChecker.createInstance()` instead of `InternetConnectionChecker()` |
| `Cannot invoke a non-'const' constructor where a const expression is expected` | Remove `const` keyword or make the widget's fields `final` |
| `Couldn't find constructor 'InternetConnectionChecker'` | Same as above — version 3.x removed the default constructor |

### Build command (after all fixes)

```bash
export PATH="/root/flutter/bin:$PATH"  # or wherever Flutter SDK is
export JAVA_HOME="/usr/lib/jvm/java-17-openjdk-amd64"
cd /path/to/project
flutter clean
flutter pub get
flutter build apk --debug
```
