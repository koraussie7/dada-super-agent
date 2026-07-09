---
name: flutter-development
description: Building, debugging, and maintaining Flutter applications — SDK upgrades, package API changes, compilation error resolution, and static analysis
category: software-development
trigger: |
  User asks about Flutter development, debugging, or compilation errors
  Working with .dart files or pubspec.yaml
  Flutter SDK or package upgrade task
  flutter analyze shows errors
  User asks to redesign the app UI or clone another app's appearance ("clone this UI", "make it look like X", "UI 똑같이 복제")
  Theme migration task (dark→light, color palette change)
---

# Flutter Development

## Steps

### 1. Assess the environment

1. Check Flutter version: `flutter --version`
2. Verify project structure (pubspec.yaml, lib/)
3. Resolve dependencies: `flutter pub get`

### 2. Run static analysis

```
flutter analyze
```

Categorize issues by severity:
- **Errors** — block compilation, fix first
- **Warnings** — unused imports/variables, won't block build
- **Info** — style, deprecated APIs, code conventions

### 3. Resolve SDK API changes

When Flutter SDK renames/removes an API (common after SDK upgrade):

1. Search the SDK source: `grep -r "ClassName" /opt/flutter/packages/flutter/lib/`
2. Check if the class moved to a different sub-package (e.g., material → cupertino)
3. Add the correct import
4. Common patterns: `scrollEnabled` → `scrollGesturesEnabled`, `Color.value` → `Color.toARGB32()`

### 4. Resolve package API changes

When a pub.dev package changes its API:

1. Find the installed version: check `.dart_tool/package_config.json`
2. Locate the source: `~/.pub-cache/hosted/pub.dev/<package>-<version>/`
3. Search for the class/method to find the current signature
4. For widgets: check the constructor parameters in the class definition
5. For controller methods: check the controller source

### 5. Handle Dart private class visibility

Private classes (prefixed with `_`) can't be referenced outside their Dart file/library.

- If a State class is used as a type argument in another file, make it public
- Rename `_FooState` → `FooState` in both the definition and all consumers
- Update all `GlobalKey<_FooState>` → `GlobalKey<FooState>`

### 6. Fix deprecated APIs

Common deprecation fixes:

- `withOpacity(0.5)` → `withValues(alpha: 0.5)`
- `Color.value` → `Color.toARGB32()` or use `.r`, `.g`, `.b`, `.a`
- `CupertinoPageTransitionsBuilder` → add `import 'package:flutter/cupertino.dart'`
- `CameraUpdate.newLatLngBounds(b, p, p, p, p)` → `CameraUpdate.newLatLngBounds(b, left: p, top: p, right: p, bottom: p)` (0.25.x) or `CameraUpdate.newLatLngBounds(b)` (0.26.x+)
- `Switch(activeThumbColor: color)` → `Switch(thumbColor: WidgetStateProperty.all<Color?>(color))`
- `removeSymbol(stringId)` → store `Symbol` object from `addSymbol()`, then `removeSymbol(symbol)`

### 7. Verify

```
flutter analyze
```

Confirm zero errors before proceeding.

## Pitfalls

- Always check the actual Flutter SDK or package source — don't guess the new API from memory or outdated docs
- Private Dart classes cannot cross file boundaries; make them public with a meaningful name if referenced externally
- Fix errors first (block compilation), then warnings (unused code), then info (style/conventions)
- Package APIs can differ between versions; always check the installed version's source
- **Don't skip the SPA fallback rewrite in Caddy for Flutter Web** — Flutter Web uses client-side routing. Direct navigation to `/app/send-money` 404s without `@not_file { not file } rewrite @not_file /app/index.html`.
- **Don't set Java 23 JRE as JAVA_HOME** — JRE has no `javac`, Gradle build fails. Use JDK 17 instead.
- **Don't skip the `namespace` field** in `android/app/build.gradle` — AGP 8.x fails without it.
- **Don't use `apply from: "$flutterRoot/packages/flutter_tools/gradle/flutter.gradle"`** in Flutter 3.32+ — use `apply plugin: 'dev.flutter.flutter-gradle-plugin'` and update settings.gradle.
- **Don't keep `compileSdkVersion 33`** — update to `compileSdk 34` for AGP 8.x.
- **Don't use `kotlin-stdlib-jdk7`** — use `kotlin-stdlib` with Kotlin 2.x.
- **Don't use `com.android.support:multidex`** — Flutter handles multidex via `multiDexEnabled true` in defaultConfig.
- **Don't ignore `buildFeatures.buildConfig true`** — many Firebase/notification plugins need it in AGP 8.x.
- **Don't ignore `font_awesome_flutter` SDK compatibility** — if Dart SDK is older than `3.9.0`, use `font_awesome_flutter: ^10.9.1` instead of `^11.0.0`.
- **Beware `patch` tool double-escaping backslashes in URLs** — when modifying `distributionUrl` in `gradle-wrapper.properties`, the original file uses escaped backslashes (`https\\://`). The `patch` tool may double-escape them to `https\\\\://`. After patching, ALWAYS verify the result with `read_file` and fix if needed: `distributionUrl` must read `https\\://` (single escaped backslash before `:`), not `https\\\\://`.

### Flutter SDK Path

On this server, Flutter is installed at `/root/flutter/` but not on PATH:

```bash
export PATH="/root/flutter/bin:$PATH"
flutter --version
```

Multiple SDK versions exist: `/opt/flutter_324/`, `/opt/flutter_327/`. The current active one is `/opt/flutter/`. Always use this one for builds.

### Flutter Web Responsive Navigation — Separate Top & Bottom Nav

**Problem:** Flutter Web apps default to a mobile-first layout (single bottom nav bar). On desktop widths, this feels wrong — the user expects a web-style top nav (horizontal service shortcuts) AND a bottom nav (app tabs/menu). On mobile, users may also want visible service shortcuts rather than hiding them in a drawer.

**Core principle: Top nav and bottom nav MUST show DIFFERENT items.** Never duplicate the same menu items in both bars — that confuses users and wastes layout space.

**Pattern A — Desktop-only top nav (conservative):**
- **Top nav** → horizontal scrollable service bar (visible >=600px width)
- **Bottom nav** → persistent app tabs (always visible)
- **Mobile (<600px)** → bottom nav only (top nav hidden, services in drawer)

**Pattern B — Always-visible top nav (for service-heavy apps):**
- **Top nav** → service shortcuts, visible on ALL screen sizes
- **Bottom nav** → app navigation, always visible
- **Desktop (>=600px)** → top nav = icons + labels, 64px height
- **Mobile (<600px)** → top nav = icons ONLY (no labels), 52px height (compact)

**Implementation (Pattern B — responsive, always-visible):**

```dart
// In Scaffold body, wrap body content with Column
Scaffold(
  body: Column(
    children: [
      // Top nav: service shortcuts (ALL screen sizes)
      LayoutBuilder(
        builder: (context, constraints) {
          return const TopNavBar();
        },
      ),
      Expanded(child: IndexedStack(...)), // actual page content
    ],
  ),
  bottomNavigationBar: BottomNavBar(...), // always visible
)
```

### Flutter Web: Scaffold body renders blank (zero height)

**Symptom:** On Flutter Web (CanvasKit), the bottom navigation bar and floating buttons render, but the `Scaffold.body` area is completely blank.

**Root cause:** Using a `Stack` (especially one containing a `Positioned` widget with negative offset for a floating button above the nav bar) as `Scaffold.bottomNavigationBar` causes the body to receive zero height constraints.

**Fix:** Replace the `bottomNavigationBar` pattern with a `Column` + `Expanded` layout:

```dart
// Broken on Flutter Web CanvasKit
Scaffold(
  body: myBody,
  bottomNavigationBar: Stack(
    clipBehavior: Clip.none, children: [
      Container(child: SafeArea(child: Row(...))),
      Positioned(top: -16, child: floatingButton),
    ],
  ),
)

// Working on Flutter Web
Scaffold(
  body: Column(children: [
    Expanded(child: myBody),
    Stack(clipBehavior: Clip.none, children: [
      Container(child: SafeArea(child: Row(...))),
      Positioned(top: -16, child: floatingButton),
    ]),
  ]),
)
```

### 11. UI Redesign / Theme Migration — Clone a target app's look and feel

When the user asks to make the Flutter app look like another website or app (e.g., "이거랑 똑같이 만들어" / "clone this UI"), follow this systematic process.

#### 11.1 Analyze the target design

1. **Visit the target site** using the browser tool (browser_navigate + browser_vision) to capture visual design
2. **Identify the CSS/design system**:
   - Download CSS files via curl and extract class names
   - Identify brand colors (look for `background`, `color`, `border-color` values)
   - Look for button styles (`.btn`, `.btn-primary`), border-radius values
3. **Extract design tokens**:

   | Token | How to find |
   |---|---|
   | Primary color | Brand color in buttons, headers, links |
   | Background | Page body color (white ≠ light gray) |
   | Surface/Card | Container background colors |
   | Border radius | `.btn`, `.card`, `.modal` border-radius values |
   | Shadows | `.box-shadow` declarations |
   | Font | `font-family` on body |
   | Spacing | `padding`, `margin` on containers |

4. **For SPA sites** (React, Vue): download the JS bundle and extract chunk names via `i.e(function)` in webpack output to discover page/routing structure

#### 11.2 Map to Flutter theme system

1. **Create new color_constants.dart** with the extracted palette:

   ```dart
   // Example: utransfer.com purple theme
   const primaryAppColor = Color(0xFF5D30A5);  // brand purple
   const primaryLightColor = Color(0xFF7B4FBF);
   const primaryDarkColor = Color(0xFF3E1E7A);
   const secondaryColor = Color(0xFF1AB1C0);   // teal accent
   const whiteColor = Color(0xFFFFFFFF);
   const scaffoldBackgroundColor = Color(0xFFF5F6F9);
   const textPrimaryColor = Color(0xFF141414);
   const textSecondaryColor = Color(0xFF666666);
   const dividerColor = Color(0xFFE4E5E7);
   ```

2. **Update theme_manager.dart** — switch from dark→light (or vice versa), set all Material3 theme slots:

   ```dart
   theme: ThemeData(
     useMaterial3: true,
     brightness: Brightness.light,
     scaffoldBackgroundColor: scaffoldBackgroundColor,
     colorScheme: ColorScheme.light(
       primary: primaryAppColor,
       secondary: secondaryColor,
       surface: cardBackgroundColor,
       ...
     ),
     appBarTheme: AppBarTheme(
       backgroundColor: whiteColor,
       elevation: 0,
       centerTitle: true,
       titleTextStyle: TextStyle(color: textPrimaryColor, ...),
     ),
     elevatedButtonTheme: ElevatedButtonThemeData(
       style: ElevatedButton.styleFrom(
         backgroundColor: primaryAppColor,
         foregroundColor: whiteColor,
         shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(25)),
       ),
     ),
     bottomNavigationBarTheme: BottomNavigationBarThemeData(
       backgroundColor: whiteColor,
       selectedItemColor: primaryAppColor,
       unselectedItemColor: greyScale500,
       type: BottomNavigationBarType.fixed,
     ),
   )
   ```

3. **Switch main.dart** to use lightTheme (or the new theme):
   ```dart
   theme: themeManager.lightTheme,
   darkTheme: themeManager.lightTheme,
   ```

#### 11.3 Update screens systematically

Order of updates (highest visual impact first):

1. **color_constants.dart** — new palette
2. **theme_manager.dart** — new theme
3. **main.dart** — switch theme type
4. **main_app.dart** — bottom nav styling (colors, icons)
5. **HomeScreen** — largest redesign: gradient header, balance card, quick actions, exchange rate, transaction list
6. **ProfileScreen** — menu cards, avatar, logout button
7. **TransactionsScreen** — grouped by date, card-style items
8. **Login/Signup** — white bg + purple accent
9. **Sub-screens** (send money, fund wallet, PIN entry)

Key patterns for each screen:
- Replace hardcoded colors with theme/color_constants references
- Replace `withOpacity(0.5)` with `withValues(alpha: 0.5)` (Dart 3.8+)
- Standardize border radius (12px cards, 16px containers, 25px buttons)
- Use container cards with `border: Border.all(color: dividerColor)` for light themes
- Replace asset icons with Material icons where possible

#### 11.4 Handle deprecated color references

When renaming color constants (e.g., removing `secondaryAppColor` / `tertiaryAppColor`):

```bash
# Find all references before changing color_constants.dart
grep -rn "secondaryAppColor" lib/ --include="*.dart"
grep -rn "tertiaryAppColor" lib/ --include="*.dart"
```

Replace systematically:
- `secondaryAppColor` → `primaryAppColor` (most cases) or `textPrimaryColor`
- `tertiaryAppColor` → `tertiaryColor` (if keeping the concept) or `primaryLightColor`

Also fix `validator:` parameter reference if CustomTextField changed back to TextFormField.

#### 11.5 Add missing layout constants

If the new screens reference layout values that don't exist yet in `global_constants.dart`:

```dart
// Common additions (computed from screenHeight 926 baseline):
final heightValue4 = screenHeight / 231.5;
final heightValue6 = screenHeight / 154.33;
final heightValue8 = screenHeight / 115.75;
final heightValue12 = screenHeight / 77.16;
final heightValue14 = screenHeight / 66.14;
final heightValue16 = screenHeight / 57.875;
final heightValue52 = screenHeight / 17.80;
final value8 = screenWidth / 53.5;
```

#### 11.6 Build and verify

```bash
flutter clean
flutter pub get
flutter analyze  # fix errors first, then warnings
flutter build web --release  # or apk for mobile
```

#### 11.7 Pitfalls

- **Don't change theme from dark to light without also updating all screen backgrounds** — screens that had `scaffoldBackgroundColor` set to a dark color will look wrong if the color_constants definition changed but individual screens still reference it
- **Don't forget `HeightSpace` widget import** — when rewriting screens, ensure `import 'package:pay_mobile_app/widgets/height_space.dart'` is present if the screen uses `HeightSpace()`
- **Don't skip `delete_existing_files_first` before `flutter clean`** — stale build cache causes hard-to-debug rendering issues after theme changes
- **`withOpacity()` is deprecated in Dart 3.8+** — replace with `withValues(alpha: 0.5)` on every usage
- **Verify BottomNavigationBar on both mobile and web** — `type: BottomNavigationBarType.fixed` + shadow shadow via container wrapping works best cross-platform
- **AppBar `scrolledUnderElevation`** — set this to prevent the app bar from getting a shadow when list scrolls under it on light themes
- **Contrast check** — purple buttons with white text need confirmation the purple is dark enough (#5D30A5 works, lighter purples need white text with bold weight)

### Flutter Web: Silent blank body due to missing Provider

**Debugging workflow:**

1. Open browser DevTools console — look for `Provider<minified:XXX> not found` messages
2. Find all provider consumption sites: `grep -rn "context\\.watch\\|context\\.read\\|Provider\\.of" lib/ | grep -v "\\.g\\.dart"`
3. Cross-reference every consumed type against registered providers in `main.dart` MultiProvider list
4. For `StatelessWidget`s using `context.watch<T>()` — replace with safe try-catch pattern
5. Wrap optional/dynamically-injected provider reads in try-catch

### 8. Gradle/AGP/Kotlin version mismatch (Flutter build fails)

When an older Flutter project fails with Gradle/Java compatibility errors like `Unsupported class file major version`, or plugin namespace errors, follow this upgrade procedure.

#### 8.1 Diagnose the build failure

```bash
flutter build apk --debug 2>&1 | tail -20
```

Common error signatures:
- `Unsupported class file major version N` → Gradle too old for installed JDK (Java 23 = version 67, Java 21 = 65, Java 17 = 61)
- `Namespace not specified` → AGP 8.x requires explicit namespace in all modules
- `defaultConfig contains custom BuildConfig fields, but the feature is disabled` → AGP 8.x disables BuildConfig by default
- `You are applying Flutter's app_plugin_loader Gradle plugin imperatively` → Flutter 3.x requires declarative plugin blocks
- `Could not create an instance of type com.android.build.api.variant.impl.LibraryVariantBuilderImpl` → old plugin lacks namespace

#### 8.2 Java/Gradle compatibility

| Java version | Minimum Gradle | Recommended Gradle | Minimum AGP |
|---|---|---|---|
| Java 17 (recommended) | 7.3 | 8.10+ | 8.2+ |
| Java 21 | 8.5 | 8.11+ | 8.5+ |
| Java 23 | 8.8 | 8.12+ | 8.7+ |

```bash
# Check installed Java
java -version
ls /usr/lib/jvm/
# Use JDK 17 if available (it has javac, JRE 23 may not)
export JAVA_HOME="/usr/lib/jvm/java-17-openjdk-amd64"
```

#### 8.3 Update Gradle wrapper

Edit `android/gradle/wrapper/gradle-wrapper.properties`:

```properties
distributionUrl=https\://services.gradle.org/distributions/gradle-8.10.2-all.zip
```

#### 8.4 Update root build.gradle

```groovy
buildscript {
    ext.kotlin_version = '2.0.21'
    dependencies {
        classpath 'com.android.tools.build:gradle:8.7.3'
        classpath "org.jetbrains.kotlin:kotlin-gradle-plugin:$kotlin_version"
        classpath 'com.google.gms:google-services:4.4.2'
    }
}
```

#### 8.5 Migrate settings.gradle for Flutter 3.x+

```groovy
pluginManagement {
    def flutterSdkPath = {
        def properties = new Properties()
        file("local.properties").withInputStream { properties.load(it) }
        def flutterSdkPath = properties.getProperty("flutter.sdk")
        assert flutterSdkPath != null
        return flutterSdkPath
    }()
    includeBuild("$flutterSdkPath/packages/flutter_tools/gradle")
    repositories { google(); mavenCentral(); gradlePluginPortal() }
}
plugins {
    id "dev.flutter.flutter-plugin-loader" version "1.0.0"
    id "com.android.application" version "8.7.3" apply false
    id "org.jetbrains.kotlin.android" version "2.0.21" apply false
}
include ":app"
```

#### 8.6 Update app/build.gradle for AGP 8.x

```groovy
apply plugin: 'com.android.application'
apply plugin: 'kotlin-android'
apply plugin: 'dev.flutter.flutter-gradle-plugin'

android {
    compileSdk 34
    namespace "com.your.app.id"
    ndkVersion "27.0.12077973"
    compileOptions {
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = '17' }
    defaultConfig {
        minSdk 23
        targetSdk 34
    }
    buildFeatures { buildConfig true }
}
dependencies {
    implementation "org.jetbrains.kotlin:kotlin-stdlib:$kotlin_version"
}
```

#### 8.7 Plugin fix (missing namespace/BuildConfig)

```groovy
// In root android/build.gradle
subprojects {
    afterEvaluate { project ->
        if (project.hasProperty('android')) {
            project.android {
                buildFeatures { buildConfig true }
            }
        }
    }
}
```

#### 8.8 Firebase options

Create `lib/firebase_options.dart` manually from `google-services.json` values if missing.

#### 8.9 Remove package from AndroidManifest.xml files

When migrating to AGP 8.x, the `package` attribute in AndroidManifest.xml clashes with the new `namespace` field in build.gradle. **All three** manifest files need the `package` attribute removed:

```bash
# Check all three files
grep 'package=' android/app/src/main/AndroidManifest.xml
grep 'package=' android/app/src/debug/AndroidManifest.xml
grep 'package=' android/app/src/profile/AndroidManifest.xml

# Fix: remove package="..." from <manifest> tag in each
# From: <manifest xmlns:android="..." package="com.example.app">
# To:   <manifest xmlns:android="...">
```

The `namespace` in `android/app/build.gradle` replaces it:
```groovy
android {
    namespace "com.your.app.id"
}
```

#### 8.10 Override NDK version (if plugins need newer NDK)

When plugin dependencies print warnings about NDK version mismatch, fix by replacing `ndkVersion flutter.ndkVersion` with the explicit version:

```groovy
android {
    ndkVersion "27.0.12077973"  // instead of: ndkVersion flutter.ndkVersion
}
```

#### 8.11 Fix Gradle JVM heap for Jetifier (large projects)

Jetifier processing of Flutter's engine JARs can run out of heap with the default:

```properties
# In android/gradle.properties
org.gradle.jvmargs=-Xmx4G  # was: -Xmx1536M
```

#### 8.12 Remove broken plugins (v1 embedding removed in Flutter 3.32+)

Flutter 3.32+ removed `PluginRegistrantCallback` and `FlutterMain`. Old plugins fail with `cannot find symbol`. Procedure: remove from pubspec.yaml, remove Dart imports/usages, stub the class.

**awesome_notifications removal pattern:**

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

#### 8.13 Update SDK constraint for Dart 3

```yaml
# pubspec.yaml
environment:
  sdk: ">=3.0.0 <4.0.0"  # was: ">=2.19.4 <3.0.0"
```

#### 8.14 internet_connection_checker API change

When upgrading from 1.x to 3.x:

```dart
// 1.x API (removed):
InternetConnectionChecker().hasConnection

// 3.x API:
InternetConnectionChecker.createInstance().hasConnection
```

#### 8.15 win32 package Dart 3.8+ compatibility

`win32` 5.0.x through 5.5.x use `UnmodifiableUint8ListView` which is removed in Dart 3.5+ (Flutter 3.32+ uses Dart 3.8). Fix:

```yaml
# pubspec.yaml
environment:
  sdk: ">=3.0.0 <4.0.0"
dependencies:
  win32: ^5.15.0  # requires Dart ^3.8.0, has the fix
```

Version compatibility: win32 >=5.13.0 requires sdk ^3.7.0; win32 >=5.15.0 requires sdk ^3.8.0.

#### 8.16 Clear cache & build

```bash
flutter clean
flutter pub get
export JAVA_HOME="/usr/lib/jvm/java-17-openjdk-amd64"
flutter build apk --debug
```

#### 8.17 Runaway Ffmpeg Process Debugging and Workaround

When `ffmpeg` processes continuously respawn, consuming all system resources and preventing Flutter builds, follow this advanced debugging and workaround procedure.

**Diagnose:**
- `top`, `free -h` to confirm high CPU/memory load and swap usage.
- `ps aux | grep ffmpeg` to list `ffmpeg` processes and their PIDs.
- `ps -efH | grep ffmpeg` to identify parent processes (PPID) in a hierarchical view. Repeat for parent processes until the root cause is found.

**Common Culprits & Checks:**
- **Crontab:** `crontab -l` (check for `@reboot` or frequent entries). If found, temporarily disable with `crontab -r` (backup first!).
- **`pm2`:** `pm2 list` (check for managed processes like `dada-server`). If found, `pm2 stop <process_name>` or `pm2 delete <process_name>`.
- **`systemd` Services (Global/User):**
  - Global: `systemctl list-units --type=service --all | grep ffmpeg` (or related script name like `hls_transcode`).
  - User: `systemctl --user list-units --type=service --all | grep ffmpeg` (for services running under `systemd --user`).
- **Autostart Scripts:** Check `.bashrc`, `.profile`, `.zshrc` for background execution commands (`nohup`, `&`).
- **Directory Watchers:** Scripts that monitor directories (e.g., `/data/universe-videos/`) for new files and trigger `ffmpeg` (e.g., `hls_transcode.py`).

**Ultimate Workaround (When Root Cause Unidentifiable):**
1. **Temporarily Disable `ffmpeg` Binary:**
   - Rename the `ffmpeg` executable: `mv /usr/bin/ffmpeg /usr/bin/ffmpeg.bak`
   - **Pitfall:** Ensure you have permissions to do this. This will break any service relying on `ffmpeg`.
2. **Restrict Target Directory Access:**
   - Remove all permissions from the target directory: `chmod 000 /data/universe-videos/` (Replace with the actual directory `ffmpeg` is trying to access). 
   - **Pitfall:** This will prevent ANY access to the directory by ANY user/process. Restore permissions after debugging.
3. **Force Kill Remaining Processes:** `killall -9 ffmpeg`
4. **Verify System Resources:** `free -h`, `top` to confirm load reduction.

**Restoration Steps (AFTER resolving the issue):**
1. **Restore `ffmpeg` Binary:** `mv /usr/bin/ffmpeg.bak /usr/bin/ffmpeg`
2. **Restore Directory Permissions:** `chmod 755 /data/universe-videos/` (or the original permissions if known).

### 9. Korean localization (hardcoded string replacement)

When the app has no i18n framework, replace all user-facing English strings directly.

#### 9.1 Find strings

```bash
grep -rn 'Text(\|labelText:\|hintText:\|buttonText:\|label:' lib/features/ --include='*.dart'
```

#### 9.2 Key replacements

| Screen | English → Korean |
|---|---|
| Bottom nav | Home/Transactions/Profile → 홈/거래내역/프로필 |
| HomeScreen | "Total Balance" → "총 잔액", "Hi," → "안녕하세요", "Quick Actions" → "바로가기" |
| SendMoneyScreen | "Send Money" → "송금하기", "Username" → "사용자명", "Amount" → "금액" |
| FundWalletScreen | "Add Money" → "충전하기" |
| ProfileScreen | "Edit Profile" → "프로필 수정", "Security" → "보안", "Sign Out" → "로그아웃" |

#### 9.3 Currency symbol change

```dart
// ₦ (Naira) → ￦ (KRW Won)
Text("₦ ${amountFormatter.format(balance)}", ...)
// →
Text("￦ ${amountFormatter.format(balance)}", ...)
```

### 10. Bypass auth for Flutter UI development/demo

When the app crashes on startup or you need to show the UI without the backend, strip auth entirely:

1. **Remove Firebase** from `main()` entirely (and its imports):
   ```dart
   // Remove:
   await Firebase.initializeApp(options: DefaultFirebaseOptions.currentPlatform);
   await FirebaseMessaging.instance.getInitialMessage();
   FirebaseMessaging.onBackgroundMessage(_firebaseMessagingBackgroundHandler);
   ```

2. **Skip all auth checks** — go directly to MainApp:
   ```dart
   home: MainApp(currentPage: 0),
   ```

3. **Set a dummy guest user** in initState for Provider-dependent UI:
   ```dart
   @override
   void initState() {
     super.initState();
     WidgetsBinding.instance.addPostFrameCallback((_) {
       Provider.of<UserProvider>(context, listen: false).setUserFromMap({
         "fullname": "Guest",
         "username": "guest",
         "email": "guest@dada.app",
         "id": "guest-001",
         "_id": "guest-001",
         "token": "guest-token",
         "type": "user",
         "pin": "1234",
         "isVerified": true,
       });
     });
   }
   ```

4. **Add `setUserFromMap` method to UserProvider**:
   ```dart
   void setUserFromMap(Map<String, dynamic> map) {
     _user = User.fromMap(map);
     notifyListeners();
   }
   ```

5. **Remove broken plugins** from pubspec.yaml and all Dart files.

### 10. Legacy Flutter app compat layer pattern

When a Flutter app was built for a specific backend (e.g., old Node.js API) and you migrate to a new backend (FastAPI), build a **compat layer** instead of rewriting the Flutter app.

#### 10.1 Audit what Flutter calls

```bash
grep -rn 'Uri.parse.*uri' lib/services/ lib/features/*/services/
```

#### 10.2 Create a compat router on the backend

```python
# compat.py — maps old Flutter API calls to new backend logic
router = APIRouter()

@router.post("/createUser")
def create_user(req: OldFormat, db: Session = Depends(get_db)):
    # Call new signup logic internally
    ...

@router.get("/balance/{username}")
def balance(username: str, db: Session = Depends(get_db)):
    # Calculate from new DB schema
    ...
```

#### 10.3 Handle x-auth-token header

Flutter apps often send `x-auth-token` instead of `Authorization: Bearer`. Accept both:

```python
async def verify_token(request: Request) -> dict:
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return _decode_token(auth[7:])
    token = request.headers.get("x-auth-token", "")
    if token:
        return _decode_token(token)
    raise HTTPException(401, "Not authenticated")
```

#### 10.4 Match Flutter's expected response format

Flutter `User.fromMap` reads flat fields including `_id` (MongoDB convention from old Node.js backends):

```python
return {
    "success": True,
    "token": token,
    "fullname": user.fullname,
    "username": user.username,
    "email": user.email,
    "id": user.id,
    "_id": user.id,        # Flutter reads _id, not id
    "type": "user",
    "pin": user.pin or "",
    "isVerified": user.is_verified,
}
```

#### 10.5 Key legacy format differences

| Flutter expects | What to return | Why |
|---|---|---|
| `response['message']` for balance | `{"message": 12345}` | Home service reads `jsonDecode(res.body)['message']` |
| JSON array for transactions | `[{...}, {...}]` (not wrapped) | `getTransactions` parses `json.decode(res.body) as List` |
| `_id` field in user | `"_id": user.id` | Flutter `User.fromMap` reads `map['_id']` |
| `fullNameTransactionEntity` | camelCase | `Transactions.fromJson` reads camelCase keys |
| `POST /createLoginPin/{username}` with `{"pin": "..."}` body | `{"success": true, "message": "PIN Created Successfully"}` | Auth service expects this exact message string |
| `POST /fundWallet/{username}` with `{"amount": N}` | `{"success": true, "message": N}` | Fund wallet reads amount from body, returns amount as message |

## Absorbed Skills

The following Flutter skills have been consolidated into this umbrella. Their content is preserved as references:

| Former Skill | Reference File | Topic |
|---|---|---|
| flutter-mobile | `references/flutter-mobile-crossplatform.md` | iOS/Android video, platform detection, color API, conditional exports, Android SDK setup |
| flutter-web | `references/flutter-web-deployment.md` | CSP, Caddy reverse proxy, Riverpod, map integration, build/deploy |
| flutter-firebase-to-supabase | `references/flutter-firebase-to-supabase-migration.md` | Firebase → Supabase migration (Auth, Firestore, Storage) |
| flutter-fastapi-integration-debugging | `references/flutter-fastapi-integration.md` | Flutter ↔ FastAPI contract debugging, compat layer pattern |

## References

- `references/flutter-build-migration.md` — version compatibility table, common errors table, step-by-step upgrade guide
- `references/flutter-3.44-migration.md` — Flutter 3.44 + maplibre_gl 0.26.1 API mappings
- `references/flutter-mobile-crossplatform.md` — iOS/Android differences, video player quirks, platform detection, conditional exports
- `references/flutter-web-deployment.md` — CSP, Caddy reverse proxy, Riverpod, map tiles, build/deploy
- `references/flutter-firebase-to-supabase-migration.md` — Flutter Firebase → Supabase migration (Auth, Firestore, Storage, platform config cleanup)
- `references/flutter-fastapi-integration.md` — Flutter ↔ FastAPI integration debugging, compat layer for legacy Node.js → FastAPI migration
