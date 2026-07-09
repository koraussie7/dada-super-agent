# Hyperspace & ISEK Integration (2026-05-18)

## Overview

Two new subsystem integrations were added to the DADA-AI server + Flutter app in one session:

| Feature | Server Router | Flutter Services | Flutter Screens |
|---------|---------------|------------------|-----------------|
| **HyperspaceAI** | `hyperspace.py` (15 endpoints) | `hyperspace_service.dart`, `pod_service.dart`, `payment_service.dart`, `earnings_service.dart` | `hyperspace_dashboard.dart`, `pod_screen.dart`, `wallet_screen.dart` |
| **ISEK A2A** | `isek.py` (4 endpoints) | `isek_service.dart` | `isek_agent_explorer.dart` |

## Integration Pattern

Both used the same 3-layer pattern in parallel via delegate_task:

1. **Server router** (`/root/DADA-AI/server/app/routers/*.py`) — FastAPI APIRouter with httpx proxying
2. **Flutter services** (`lib/services/*.dart`) — ChangeNotifier with HTTP client + polling
3. **Flutter screens** (`lib/screens/*.dart`) — Provider-based UI with app state

### Server Router Template

```python
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
import httpx

router = APIRouter(tags=["subsystem"])

ENDPOINT = os.getenv("SUBSYSTEM_URL", "http://localhost:port")

@router.get("/subsystem/health")
async def health():
    try:
        async with httpx.AsyncClient(timeout=5) as c:
            r = await c.get(f"{ENDPOINT}/health")
            return {"online": r.status_code == 200}
    except Exception as e:
        return {"online": False, "error": str(e)}
```

### Flutter Service Template

```dart
class SubsystemService extends ChangeNotifier {
  final http.Client _client = http.Client();
  Timer? _pollTimer;
  bool _online = false;
  String? _error;

  Future<void> startPolling() async {
    _pollTimer?.cancel();
    _pollTimer = Timer.periodic(const Duration(seconds: 30), (_) => fetchStatus());
    await fetchStatus();
  }

  Future<void> fetchStatus() async { /* GET /subsystem/health */ }

  @override
  void dispose() { _pollTimer?.cancel(); _client.close(); super.dispose(); }
}
```

## Server Restart Critical

After adding new routers to `main.py` or modifying any `routers/*.py`:

```bash
# Find and kill uvicorn on port 8000
kill $(lsof -t -i:8000) 2>/dev/null; sleep 2
# Restart
cd /root/DADA-AI/server && ./venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

**Verify routes are actually registered** (don't trust source file alone):
```bash
curl -s http://localhost:8000/openapi.json | python3 -c "
import json,sys; d=json.load(sys.stdin)
paths = [p for p in d['paths'] if 'subsystem' in p]
print(f'{len(d[\"paths\"])} total routes, {len(paths)} subsystem routes')
for p in sorted(paths): print(f'  {p}')
"
```

## Provider Registration Pattern

In `main.dart`, add ChangeNotifierProvider for each new service:

```dart
ChangeNotifierProvider(create: (_) => HyperspaceService()..startPolling()),
ChangeNotifierProvider(create: (_) => HyperspacePodService()),
ChangeNotifierProvider(create: (_) => HyperspacePaymentService()),
ChangeNotifierProvider(create: (_) => HyperspaceEarningsService()),
ChangeNotifierProvider(create: (_) => ISEKService()..startPolling()),
```

## Route Registration Pattern

```dart
case '/hyperspace/dashboard':
  return MaterialPageRoute(builder: (_) => const HyperspaceDashboard());
case '/hyperspace/pod':
  return MaterialPageRoute(builder: (_) => const HyperspacePodScreen());
case '/hyperspace/wallet':
  return MaterialPageRoute(builder: (_) => const HyperspaceWalletScreen());
case '/isek/explorer':
  return MaterialPageRoute(builder: (_) => const ISEKAgentExplorer());
```

## Navigation Tab Pattern

For `bottom_nav.dart`, add `Icons.hub` for Hyperspace:

```dart
NavigationDestination(
  icon: Icon(Icons.hub_outlined),
  selectedIcon: Icon(Icons.hub),
  label: 'Hyperspace',
),
```

## Deploy After Changes

```bash
# Flutter web build (takes ~2 min)
cd /root/liberty-reach/flutter_app
/opt/flutter/bin/flutter build web --wasm --strip-wasm -O4

# Deploy
cp -r build/web/* /var/www/privseai/build/web/
```
