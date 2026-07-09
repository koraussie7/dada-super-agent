# External Integration Pattern

> All major external integrations (HyperspaceAI, ISEK, AGiXT) follow the same architecture:

```
Flutter Screen → Flutter Service (ChangeNotifier) → server.py proxy endpoints → External Service
```

## Integration Layers

| Layer | File | Role |
|-------|------|------|
| **Server proxy** | `server.py` + `/app/routers/<name>.py` | Proxies requests to external API, manages API keys, CORS |
| **Flutter Service** | `lib/services/<name>_service.dart` | `ChangeNotifier` with HTTP client, state management |
| **Flutter Screen** | `lib/screens/<name>_screen.dart` | UI with `context.watch<Service>()` |

## Why Server-Side Proxy (not Flutter SDK)

| Reason | Detail |
|--------|--------|
| **API key security** | Keys stay on server, never exposed in Flutter's WASM bundle (which can be decompiled) |
| **CORS** | External APIs don't need CORS — the server proxy runs on the same origin |
| **Bundle size** | No heavy SDKs in Flutter WASM binary |
| **Unified control** | All integrations share the same server.py routing pattern |

## Current Integrations

| Integration | Server Endpoint Prefix | Flutter Service | Purpose |
|-------------|----------------------|----------------|---------|
| HyperspaceAI | `/hyperspace/*` | `HyperspaceService` | P2P AI inference network (2M+ nodes) |
| ISEK | `/isek/*` | `ISEKService` | Agent-to-Agent communication (Google A2A) |
| AGiXT | `/agixt/*` | `AGiXTService` | AI agent automation (chains, prompts, memory) |

## Adding a New Integration

1. Add proxy endpoints to `server.py` (or a new router file under `/app/routers/`)
2. Create `lib/services/<name>_service.dart` extending `ChangeNotifier`
3. Add `ChangeNotifierProvider` to `main.dart` MultiProvider
4. Create `lib/screens/<name>_screen.dart` with `context.watch<Service>()`
5. Add card to DS screen or (if critical) add bottom nav tab
6. Build: `flutter build web --release` (NOT `--wasm` — `geolocator_web` depends on `dart:html`)

## Dart Typing Pitfall: `Future<List<String>>` with `.toList()`

When returning a filtered/transformed list from a function with return type `Future<List<String>>`:

```dart
// ❌ WRONG — compiler error: can't return List<dynamic>
return cmds.entries
    .where((e) => e.value == true)
    .map((e) => e.key)  // ← type inferred as MapEntry, not String
    .toList();

// ✅ FIX — use explicit type parameter on .map()
return cmds.entries
    .where((e) => e.value == true)
    .map<String>((e) => e.key as String)  // ← explicit type
    .toList();
```

This happens because `cmds.entries` returns `Iterable<MapEntry<String, dynamic>>`, so `.map((e) => e.key)` returns `Iterable<String>` but `.toList()` loses the generic type. Always use `.map<String>()` when the return type is `Future<List<String>>`.
