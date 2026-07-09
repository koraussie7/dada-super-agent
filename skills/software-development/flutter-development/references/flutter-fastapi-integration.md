# Flutter + FastAPI Integration Debugging

Verify that Flutter frontend services and FastAPI backend are properly connected.

## Debugging Checklist

### 1. Check Flutter Service Base URLs
```bash
grep -n "_baseUrl\|baseUrl" lib/services/*.dart
```
Problems: hardcoded wrong domain, mismatch between `AppConstants.apiBaseUrl` vs hardcoded strings.

### 2. Compare API Calls vs Server Endpoints
```bash
grep -rn "Uri.parse.*\/path" lib/services/
grep -rn "router.*\/path" server/app/routers/
```

### 3. Verify Server Router Registration
```bash
grep "include_router" server/app/main.py
```

### 4. Match Request Fields to Server Models
Compare JSON body fields in Dart service vs Pydantic model fields.

### 5. Test Live Endpoints
```bash
curl -s http://localhost:8000/endpoint/path | python3 -m json.tool
```

### 6. Restart Server
- PM2: `pm2 restart dada-ai-server --update-env`
- Manual (use project venv, not system python):
  ```bash
  cd /root/DADA-AI/server
  ./venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
  ```

## Common Bug Patterns
| Bug | Likely Cause |
|---|---|
| Wallet won't connect | Missing `/blockchain/address` endpoint |
| Rewards not recording | Wrong base URL or field names |
| Leaderboard empty | Points not reaching `leaderboard.db` |
| Feature shows nothing | Service not registered in `MultiProvider` |

## Python Path / Wrong-Venv ImportError
Always use the project's own venv binary (`./venv/bin/uvicorn`), not `python3 -m uvicorn` which resolves to hermes-agent's venv. Pydantic version mismatch causes `ImportError: cannot import name 'IncEx'`.

## Legacy Flutter App Compat Layer
When migrating from old Node.js backend to FastAPI:
- Create a compat router mapping old paths
- Accept `x-auth-token` header as well as `Authorization: Bearer`
- Match old response format exactly (`_id`, flat JSON, camelCase keys)
