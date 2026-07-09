# Authentication / Social Login System

## Architecture

```
Flutter App (social SDK: Kakao/Apple/Google/Facebook)
    ↓ ID Token
Firebase Auth (verifies token)
    ↓ verified token
POST /auth/social-login (our FastAPI server)
    ↓ our JWT
All subsequent API calls use Bearer <jwt>
```

## Server-side (`app/auth/`)

| File | Purpose |
|------|---------|
| `auth_handler.py` | JWT create/decode (python-jose HS256), Firebase Admin SDK token verification |
| `auth_routes.py` | `POST /auth/social-login` (token exchange), `POST /auth/refresh`, `GET /auth/me` |
| `dependencies.py` | `get_current_user` (auth required) + `get_optional_user` (auth optional) FastAPI dependencies |
| `SETUP_GUIDE.md` | Step-by-step config guide for Kakao/Apple/Google/Facebook dev consoles |

## Token lifecycle

- **JWT expiry:** 72 hours (configurable via `JWT_EXPIRY_HOURS` env var)
- **Algorithm:** HS256, secret in `JWT_SECRET` env var
- **Firebase service account:** `/root/DADA-AI/server/firebase-service-account.json` (not committed to git)

## Enabling auth on routes

```python
from app.auth.dependencies import get_current_user, get_optional_user

# Auth required (payment, booking, profile)
app.include_router(router, dependencies=[Depends(get_current_user)])

# Auth optional (chat, browsing)
@router.post("/chat")
async def chat(req: Request, user: Optional[dict] = Depends(get_optional_user)):
    pass
```

## Dev mode (no Firebase)

When `firebase-service-account.json` is absent, the server falls back to dev mode:
- Accepts any token as valid
- Creates synthetic user IDs (`{provider}_{token_prefix}`)
- Test: `curl -X POST http://localhost:8000/auth/social-login -H "Content-Type: application/json" -d '{"provider":"kakao","id_token":"test"}'`

## Flutter side

| File | Purpose |
|------|---------|
| `lib/services/auth_service.dart` | Token exchange provider (ChangeNotifier) — calls `/auth/social-login`, manages AuthUser state |
| `lib/screens/login_screen.dart` | Social login buttons (Kakao/Apple/Google/Facebook) + "Skip for now" |

SDKs needed in `pubspec.yaml`: `firebase_auth`, `google_sign_in`, `sign_in_with_apple`, `kakao_flutter_sdk`, `flutter_facebook_auth`

## Setup checklist

1. Firebase Console → create project → enable Kakao/Apple/Google/Facebook in Authentication
2. Download `firebase-service-account.json` → place at server path
3. Uncomment `FIREBASE_CRED_PATH` in `.env`
4. Add `google-services.json` (Android) and `GoogleService-Info.plist` (iOS)
5. Register OAuth apps on each provider's developer console
6. Call `init_firebase()` on server startup (called automatically from `auth_handler.py`)

## Files created (May 18, 2026)

- `app/auth/__init__.py`
- `app/auth/auth_handler.py` (JWT + Firebase verification)
- `app/auth/auth_routes.py` (3 endpoints)
- `app/auth/dependencies.py` (FastAPI dependencies)
- `app/auth/SETUP_GUIDE.md` (provider config docs)
- `lib/services/auth_service.dart` (Flutter token exchange)
- `lib/screens/login_screen.dart` (social login UI)
- `server/requirements.txt` (added firebase-admin, python-jose)
