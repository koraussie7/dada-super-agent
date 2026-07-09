# Navigation & Integration Architecture

## Bottom Navigation Bar

Bottom nav stays **minimal** — max 7 tabs:

| Index | Tab | Icon | Notes |
|-------|-----|------|-------|
| 0 | 홈 | home_rounded | Home |
| 1 | Loops | play_circle_filled | Short videos |
| 2 | Hotels | hotel | Hotel booking |
| 3 | 연락처 | people_alt | Contacts |
| 4 | **DS** | dashboard_rounded | Opens `puter.muhantube.com` as Puter app launcher (new tab) |
| 5 | Reward | card_giftcard | Rewards |
| 6 | 설정 | settings | Settings |

**DS button** opens `puter.muhantube.com` via `html.window.open()`. All secondary features — Hyperspace, ISEK, AGiXT, blockchain, NEMU, TeamChat, Hermes Terminal — are Puter apps, not bottom nav items.

```dart
import 'dart:html' as html;

onTap: (index) {
  if (index == DS_INDEX) {
    html.window.open('https://puter.muhantube.com', '_blank');
  } else {
    setState(() => _currentIndex = index);
  }
}
```

## Puter App Registration Flow

When adding a secondary feature:

1. **Create static files** at `/var/www/privseai/puter-apps/<app-name>/`
   - Usually a single `index.html` + optional JS/CSS
2. **Add Caddy routing** to `/etc/caddy/Caddyfile`:
   ```
   handle_path /<app-name>/* {
       root * /var/www/privseai/puter-apps/<app-name>
       file_server
   }
   ```
3. **Reload Caddy:** `systemctl reload caddy`
4. **Register app in Puter** SQLite database (`puter-database.sqlite` → `apps` table):
   ```python
   import sqlite3, json
   conn = sqlite3.connect('/root/puter/puter/data/puter-database.sqlite')
   conn.execute('''INSERT INTO apps (uid, owner_user_id, name, title, icon, index_url, approved_for_listing, timestamp)
       VALUES (?, 2, ?, ?, ?, ?, 1, ?)''',
       (f'app-{uuid4()}', 'app-name', 'App Name', 'https://privseai.com/<app-name>/', datetime.utcnow().isoformat()))
   conn.commit()
   ```
5. **App appears** on the Puter desktop for one-click access

## External Integration Architecture

### Python Backend Proxy Pattern (Central Hub)

ALL external integrations go through `server.py` as a central proxy hub. Flutter and Rust NEVER call external APIs directly:

```text
Flutter App → server.py /<integration>/* → External API/SDK
                    ↑
Rust libp2p  ←──────┘ (same proxy)
```

**Why this pattern:**
- **Security:** API keys stay server-side only (never exposed to Flutter/browser)
- **WASM compatibility:** Avoids `dart:html` / CORS issues from direct client-side calls
- **Single maintenance point:** Update one server endpoint, not every client build
- **Consistent across all integrations:** Hyperspace, ISEK, AGiXT, Marqo all follow same pattern

### Integration Route Groups

| Route | Integration | Backend | Port |
|-------|------------|---------|------|
| `/hyperspace/*` | Hyperspace AI P2P inference | CLI (subprocess) or agent API | localhost:8080 |
| `/isek/*` | ISEK A2A Agent Network | Python `isek` package | — |
| `/agixt/*` | AGiXT Agent Automation | Self-hosted Docker or api.agixt.com | 7437 |
| `/blockchain/*` | Blockchain RPC | Minima node | localhost:9002 |

### Adding a New Integration (Template)

```python
# In server.py or app/routers/<name>.py

# Config
<UPPER>_URL = os.getenv("<UPPER>_URL", "http://localhost:XXXX")
<UPPER>_KEY = os.getenv("<UPPER>_API_KEY", "")

@router.get("/<name>/health")
async def <name>_health():
    try:
        async with httpx.AsyncClient(timeout=5) as c:
            r = await c.get(f"{<UPPER>_URL}/health")
            return {"ok": r.status_code == 200, "status": "connected"}
    except Exception as e:
        return {"ok": False, "status": str(e)}
```

```dart
// In lib/services/<name>_service.dart
class <Name>Service extends ChangeNotifier {
  final http.Client _client = http.Client();
  final String baseUrl = AppConstants.apiBaseUrl;
  bool _connected = false;
  String? _error;

  Future<bool> checkHealth() async {
    try {
      final resp = await _client.get(Uri.parse('$baseUrl/<name>/health'))
          .timeout(const Duration(seconds: 10));
      _connected = resp.statusCode == 200;
      notifyListeners();
      return _connected;
    } catch (e) { _error = e.toString(); return false; }
  }

  @override
  void dispose() { _client.close(); super.dispose(); }
}
```

### Flutter-side Pattern

Each integration gets a `ChangeNotifier` service class with:
1. `http.Client` for server.py communication
2. `baseUrl` = `AppConstants.apiBaseUrl`
3. Getters for state, setter for error
4. Methods that call `server.py/<integration>/*` endpoints
5. Proper `dispose()` that closes the client

Provider registration in `main.dart`:
```dart
ChangeNotifierProvider(create: (_) => <Name>Service()),
```
