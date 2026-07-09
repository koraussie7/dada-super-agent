# Flutter Build: matrix-dart-sdk 0.40.x API Fixes

Flutter Web 빌드 시 matrix-dart-sdk 0.40.x에서 발생하는 컴파일 에러와 수정법.

## 원인

matrix-dart-sdk가 0.x → 0.40.x로 업그레이드되면서 여러 API가 변경됨. Flutter 소스(`lib/services/matrix_service.dart`, `lib/screens/chat_screen.dart`)는 이전 API를 기준으로 작성되어 4개 컴파일 에러 발생.

## 증상 (에러 메시지)

```
Error: Too many positional arguments: 0 allowed, but 1 found.
Error: The getter 'unreadCount' isn't defined for the type 'Room'.
Error: A value of type 'Map<dynamic, dynamic>' can't be assigned to a variable of type 'Map<String, dynamic>'.
Error: The getter 'timeline' isn't defined for the type 'Room'.
```

## 수정 내역

### 1. `matrix_service.dart` — `MatrixDefaultLocalizations` 생성자 변경

**문제:** `MatrixDefaultLocalizations(Locale('ko'))` — 생성자가 positional argument를 받지 않음. `getLocalizedDisplayname()`의 기본 파라미터는 `const MatrixDefaultLocalizations()` (인자 없음).

**수정:**
```dart
// BEFORE
room.getLocalizedDisplayname(MatrixDefaultLocalizations(Locale('ko')))
// AFTER
room.getLocalizedDisplayname()
```

### 2. `matrix_service.dart` — `unreadCount` → `notificationCount`

**문제:** `room.unreadCount` getter가 matrix 0.40.x에 없음.

**수정:**
```dart
// BEFORE
'unread': room.unreadCount,
// AFTER
'unread': room.notificationCount,
```

### 3. `wallet_screen.dart` — Map 타입 캐스팅

**문제:** `item is Map` 체크가 `Map<dynamic, dynamic>`으로 추론되어 `Map<String, dynamic>`에 할당 불가.

**수정:**
```dart
// BEFORE
final Map<String, dynamic> asset = item is Map ? item : {};
// AFTER
final Map<String, dynamic> asset = item is Map ? Map<String, dynamic>.from(item) : {};
```

`Map.from()`은 어떤 `Map` 타입이든 `Map<String, dynamic>`으로 안전하게 변환. `item as Map<String, dynamic>`보다 더 안전함 (런타임 타입이 `Map<String, dynamic>`이 아닌 경우에도 동작).

### 4. `chat_screen.dart` — `room.timeline` → `await room.getTimeline()`

**문제:** `room.timeline` getter가 matrix 0.40.x에 없음. 대신 `Future<Timeline> getTimeline()` 비동기 메서드 사용. `Timeline` 객체는 `.events` 리스트를 가짐.

**수정:**
```dart
// BEFORE
final timeline = room.timeline;
for (final event in timeline) { ... }

// AFTER
final timeline = await room.getTimeline();
for (final event in timeline.events) { ... }
```

**참고:** `getTimeline()`은 `Future<Timeline>`을 반환하므로 호출하는 메서드도 `async`로 변경해야 함:
```dart
// BEFORE
void _setupMatrixChat() { ... }

// AFTER
Future<void> _setupMatrixChat() async { ... }
```

**주의:** `requestHistory(historyCount: 50)`는 timeline을 반환하지 않음 — 단순히 서버에 과거 이벤트를 요청만 할 뿐, 이터레이션할 events 리스트를 제공하지 않음.

## 재발 방지

소스가 225서버에서 110서버로 rsync될 때마다 이 수정사항이 덮어쓰여질 수 있음. **권장: 225서버 소스에 직접 패치를 적용하고 rsync하라.** 225서버가 source of truth이므로.

그래도 110서버에서 긴급 패치가 필요할 경우:

```bash
# 110서버에서 실행
cd /root/liberty-reach/flutter_app

# Fix 1 & 2
sed -i 's/room.getLocalizedDisplayname(MatrixDefaultLocalizations(Locale("ko")))/room.getLocalizedDisplayname()/' lib/services/matrix_service.dart
sed -i 's/room.unreadCount/room.notificationCount/' lib/services/matrix_service.dart

# Fix 3
sed -i 's/final Map<String, dynamic> asset = item is Map ? item : {};/final Map<String, dynamic> asset = item is Map ? Map<String, dynamic>.from(item) : {};/' lib/screens/wallet_screen.dart

# Fix 4 — multi-line, requires Python
python3 << 'PYFIX'
import re
with open('lib/screens/chat_screen.dart') as f: c = f.read()

# Replace method signature
c = c.replace(
    '  void _setupMatrixChat() {',
    '  Future<void> _setupMatrixChat() async {'
)

# Replace timeline access
c = c.replace(
    '      final timeline = room.timeline;\n      for (final event in timeline) {',
    "      final timeline = await room.getTimeline();\n      for (final event in timeline.events) {"
)

with open('lib/screens/chat_screen.dart', 'w') as f: f.write(c)
print("Fix 4 applied")
PYFIX
```

## 참고

- `matrix` pub package: `^0.40.0` in `pubspec.yaml`
- Flutter 3.41.9 on 110서버 (`/opt/flutter/bin/`)
