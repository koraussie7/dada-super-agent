# Flutter Firebase → Supabase Migration

## Methodology

### Phase 1 — Analyze Firebase Surface Area
```bash
grep -E "firebase|supabase" pubspec.yaml
grep -rn "package:firebase_" lib/ --include="*.dart"
grep "google-services" android/build.gradle android/app/build.gradle
```

### Phase 2 — Data Model Mapping (Firestore → PostgreSQL)
Map each Firestore collection to a PostgreSQL table. Firestore subcollections need a separate table with FK.

### Phase 3 — pubspec.yaml Changes
```diff
-  firebase_core: ^2.13.0
-  firebase_auth: ^4.6.1
-  cloud_firestore: ^4.7.1
-  firebase_storage: ^11.2.2
+  supabase_flutter: ^2.3.0
```

### Phase 4 — Dart Code Migration

**Initialization:**
```dart
// BEFORE: await Firebase.initializeApp(options: ...)
// AFTER:  await Supabase.initialize(url: '...', anonKey: '...')
```

**Auth Migration:**
| Firebase | Supabase |
|---|---|
| `FirebaseAuth.instance` | `supabase.auth` |
| `signInWithEmailAndPassword(...)` | `signInWithPassword(...)` |
| `createUserWithEmailAndPassword(...)` | `signUp(...)` |
| `authStateChanges()` | `onAuthStateChange` |
| `user!.uid` | `user!.id` |

**Firestore → Database:**
| Firebase | Supabase |
|---|---|
| `.collection('orders')` | `supabase.from('orders')` |
| `.doc(id).get()` | `.select('*').eq('id', id).single()` |
| `.doc(id).set(data)` | `.upsert(data)` |
| `.snapshots()` (realtime) | `.stream().listen(...)` |

**Storage:**
```dart
// Before: FirebaseStorage.instance.ref('images/photo.jpg').putFile(file);
// After:  supabase.storage.from('images').upload('photo.jpg', file);
```

### Phase 5 — Platform Config Cleanup
- Remove `google-services` classpath from `android/build.gradle`
- Remove `google-services` plugin from `android/app/build.gradle`
- Remove `android/app/google-services.json`
- Remove `ios/firebase_app_id_file.json` and `ios/GoogleService-Info.plist`
- Remove `macos/firebase_app_id_file.json` and `macos/GoogleService-Info.plist`

### Phase 6 — Verify
```bash
grep -rn "package:firebase_" lib/ --include="*.dart"  # should return empty
flutter clean && flutter pub get
dart analyze lib/
```

## Common Challenges
1. **Partial migration** — Dart code migrated but platform configs still reference Firebase
2. **Firestore subcollections** — Need separate SQL table with FK
3. **Firebase Auth UIDs** are alphanumeric, Supabase uses UUIDs
4. **Supabase Realtime** is CDC-based (row-level, not field-level)
5. **RLS policies** must be explicitly configured (no default protection)
6. **OAuth redirect URIs** — Must be configured in Supabase dashboard
