# Feature Gap Audit — Backend Routes vs Flutter Screens

A systematic technique to find coded-but-unconnected features in a full-stack Flutter+FastAPI app.

## Procedure

### Step 1: List all backend routes

```bash
curl -s http://localhost:8000/openapi.json | python3 -c "
import json, sys
data = json.load(sys.stdin)
for path, methods in data.get('paths', {}).items():
    for method, detail in methods.items():
        summary = detail.get('summary', detail.get('description', ''))
        print(f'{method.upper():6s} {path}')
"
```

### Step 2: List all Flutter screens

```bash
find flutter_app/lib -name "*.dart" -type f | sort
```

### Step 3: Cross-reference by category

Group backend routes by prefix:
- `/food/*`, `/taxi/*`, `/massage/*`, `/hotel/*` → Service screens
- `/ai/*`, `/hyperspace/*`, `/isek/*`, `/blockchain/*` → AI/Blockchain screens
- `/commerce/*`, `/market*` → Commerce screens
- `/point/*`, `/payment/*`, `/wallet*` → Finance screens
- `/admin/*`, `/supplier/*` → Admin/Business screens

Check each group against Flutter screens/services. Look for routes that have no matching Dart service or screen.

### Step 4: Check navigation accessibility

Even if a screen exists, check if it's reachable:
1. `bottom_nav.dart` — Bottom nav tabs
2. `home_screen.dart` — Home page cards
3. `ds_screen.dart` — Launcher/DS menu
4. `main.dart` `routes:` map — Named routes

Screens not listed in any of these are coded but unconnected.

### Step 5: Create/reconcile the launcher

The `ds_screen.dart` serves as the "DADA 런처" (full app menu). When adding new features:
1. Import the screen at the top
2. Add a `_navCard(...)` entry under the appropriate category section
3. Ensure the screen class exists and its constructor matches (watch for required params)
4. Build and deploy

## Common Pitfalls

- **Class name mismatch**: The class name may differ from the filename (e.g. file `blockchain_dashboard_screen.dart` but class `BlockchainDashboard`, not `BlockchainDashboardScreen`)
- **Required constructor params**: Some screens require `amount`, `productId`, `description` etc. Pass empty defaults when using as a menu entry: `const ScreenName(amount: 0, productId: '', description: '')`
- **Missing Provider**: Screens using `context.watch<T>()` need the provider registered in `main.dart` `MultiProvider`. Without it, release builds silently show blank screens.
- **Service Worker cache**: After deployment, old JS may be cached. Verify with `document.querySelector('flt-glass-pane')` in browser console.

## User Preference: Use Memory Before Asking

When context seems incomplete (e.g. user references "다다앱" or a project name):
1. FIRST search session history with `session_search()`
2. THEN check persistent memory with `memory()`
3. Only ask the user as last resort

The user expects you to infer from prior context rather than ask them to explain.
