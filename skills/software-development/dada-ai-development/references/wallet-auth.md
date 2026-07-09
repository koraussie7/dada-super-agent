# Wallet-as-Identity Auth

Wallet-based login where a crypto wallet address serves as the user's account ID. No email or password needed.

## Backend: `POST /auth/wallet-login`

**File:** `server/app/auth/auth_routes.py`

```python
class WalletLoginRequest(BaseModel):
    wallet_address: str
    chain: str = "ethereum"  # ethereum, bitcoin, solana, bsc, thorchain

class WalletLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict

@router.post("/wallet-login", response_model=WalletLoginResponse)
async def wallet_login(req: WalletLoginRequest):
    uid = f"wallet_{req.chain}_{req.wallet_address.lower()}"
    access_token = create_access_token(
        user_id=uid,
        provider=f"wallet:{req.chain}",
        extra={
            "wallet_address": req.wallet_address,
            "chain": req.chain,
            "name": f"Wallet {req.wallet_address[:6]}...{req.wallet_address[-4:]}",
        },
    )
    return WalletLoginResponse(
        access_token=access_token,
        user={
            "uid": uid,
            "wallet_address": req.wallet_address,
            "chain": req.chain,
            "name": f"Wallet {req.wallet_address[:6]}...{req.wallet_address[-4:]}",
            "provider": f"wallet:{req.chain}",
        },
    )
```

**Key points:**
- UID format: `wallet_{chain}_{address}` — unique per wallet, prevents duplicate accounts
- Uses same JWT infrastructure (`create_access_token`, `JWT_SECRET`, HS256) as social login
- Returns JWT with `sub` = uid, `provider` = `wallet:{chain}`, plus address/chain in extra claims

## Flutter: AuthService

**File:** `flutter_app/lib/services/auth_service.dart`

```dart
Future<bool> walletLogin({
  required String walletAddress,
  String chain = 'ethereum',
}) async {
  final resp = await http.post(
    Uri.parse('$_baseUrl/auth/wallet-login'),
    headers: {'Content-Type': 'application/json'},
    body: jsonEncode({
      'wallet_address': walletAddress,
      'chain': chain,
    }),
  );
  if (resp.statusCode == 200) {
    final data = jsonDecode(resp.body);
    _user = AuthUser(uid: data['user']['uid'], ...);
    return true;
  }
  return false;
}
```

## Flutter: Wallet Login Screen

**File:** `flutter_app/lib/screens/wallet_login_screen.dart`
**Route:** `/auth/wallet-login`

Features:
- Chain dropdown: Ethereum, Bitcoin, Solana, BSC, THORChain (with icons)
- Wallet address text input (monospace font)
- "Connect Wallet" button → calls `AuthService.walletLogin()`
- Info banner: "No password needed. Your wallet address is your unique ID."
- Loading state with CircularProgressIndicator
- Error handling via SnackBar

## Provider Registration

```dart
// In main.dart MultiProvider
ChangeNotifierProvider(create: (_) => AuthService()),
```

**IMPORTANT:** `AuthService` was NOT registered before this feature. Any screen using `context.read<AuthService>()` will crash without this provider. Add it to the `MultiProvider` list.

## Flow

```
User opens Settings → Wallet & Account → Wallet Login
    ↓ Selects chain (ETH/BTC/SOL/BSC/THORChain)
    ↓ Enters wallet address
    ↓ Taps "Connect Wallet"
Flutter POST /auth/wallet-login {wallet_address, chain}
    ↓
Backend creates JWT: sub = "wallet_{chain}_{address}"
    ↓
Returns {access_token, user}
    ↓
Flutter stores session → logged in
```

## Registration: Auto-Create Vultisig Wallet on Signup

### Backend: `POST /auth/register`

**File:** `server/app/auth/auth_routes.py`

Creates a DADA-AI account AND a Vultisig FastVault (2-of-2 MPC) in one call.

```python
@router.post("/register", response_model=RegisterResponse)
async def register(req: RegisterRequest):
    email = req.email.strip().lower()
    display_name = req.display_name.strip() or email.split("@")[0]
    vault_name = f"dada_{email.split('@')[0]}"

    # 1. Create Vultisig FastVault with --two-step (no OTP)
    from app.routers.wallet_routes import vultisig as _vultisig
    vault_result = _vultisig(
        "create", "fast",
        "--name", vault_name,
        "--password", req.password,
        "--email", email,
        "--two-step",             # ← skip OTP verification
        password=req.password,    # ← vault password for non-interactive
    )
    vault_data = vault_result.get("data", vault_result)
    vault_id = vault_data.get("id") or vault_data.get("vaultId") or ""

    # 2. Store user in SQLite with hashed password (PBKDF2-SHA256, 100K iterations)
    pw_hash, salt = _hash_password(req.password)
    uid = f"user_{secrets.token_hex(8)}"
    conn.execute("INSERT INTO users (...) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (uid, email, display_name, pw_hash, salt, vault_id, vault_name))

    # 3. Issue JWT
    access_token = create_access_token(
        user_id=uid, provider="vultisig",
        extra={"email": email, "name": display_name, "vault_id": vault_id},
    )

    # 4. Fetch wallet addresses for display
    addr_result = _vultisig("addresses", password=req.password)
    addresses = addr_result.get("data", {}).get("addresses", addr_result)

    return {"access_token": access_token, "user": {...}, "vault": {"id": vault_id, "addresses": addresses}}
```

### Key Vultisig `create fast` Flags

| Flag | Purpose | Required |
|------|---------|----------|
| `--name <name>` | Human-readable vault name (e.g. `dada_user123`) | Yes |
| `--password <pw>` | Vault encryption password | Yes |
| `--email <email>` | Email for verification/recovery | Yes |
| `--two-step` | Skip OTP — create immediately, verify later | Yes for automation |
| `password=<pw>` kwarg | Passed via `VAULT_PASSWORD` env var so CLI doesn't prompt | Yes |

### Vultisig CLI Password Passing Conventions

The `wallet_routes.vultisig()` wrapper function passes `--vault` and sets `VAULT_PASSWORD` in the subprocess environment. The `password=` keyword argument overrides the module-level `VAULT_PASSWORD` for that call. This is critical for user vaults that have DIFFERENT passwords from the agent vault.

```python
# vault password passed per-call (not from env)
vault_result = _vultisig(
    "create", "fast", "--name", name, "--password", pw, "--email", email, "--two-step",
    password=pw,
)

# agent vault uses env var VAULT_PASSWORD
addr_result = _vultisig("addresses")
```

### Users Database

**File:** `server/users.db` (SQLite, created automatically)

```sql
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid TEXT UNIQUE NOT NULL,                -- "user_{hex8}"
    email TEXT UNIQUE NOT NULL,
    display_name TEXT NOT NULL DEFAULT '',
    password_hash TEXT NOT NULL,              -- PBKDF2-SHA256 hex
    salt TEXT NOT NULL,                       -- 16-byte random hex
    vault_id TEXT DEFAULT '',                 -- Vultisig vault ID
    vault_name TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
```

### Flutter: AuthService.register()

**File:** `flutter_app/lib/services/auth_service.dart`

```dart
Future<Map<String, dynamic>?> register({
  required String email,
  required String password,
  String displayName = '',
}) async {
  final resp = await http.post(
    Uri.parse('$_baseUrl/auth/register'),
    headers: {'Content-Type': 'application/json'},
    body: jsonEncode({
      'email': email,
      'password': password,
      'display_name': displayName,
    }),
  );
  if (resp.statusCode == 200) {
    final data = jsonDecode(resp.body);
    _user = AuthUser(uid: data['user']['uid'], ...);
    return data;  // includes vault info with addresses
  }
  return null;
}
```

### Flutter: Signup Screen

**File:** `flutter_app/lib/screens/signup_screen.dart`
**Route:** `/auth/signup`

Features:
- Display name (optional), email, password, confirm password fields
- Form validation (email format, min 6 chars, passwords match)
- "Create Account & Wallet" button → calls `AuthService.register()`
- Success dialog showing created wallet addresses per chain
- "Already have an account? Sign In" navigation back
- Info card about self-custodial wallet (BTC, ETH, SOL, BSC, THORChain)
- Fade-in animation on screen load
- Loading state with CircularProgressIndicator

### Drawer Integration

The "Create Account" option is available in the drawer menu:

```dart
// In widgets/animated_drawer.dart — More category
_DrawerItem(
  label: 'Create Account',
  icon: Icons.person_add_rounded,
  routeName: '/auth/signup',
  category: DrawerCategory.more,
  accentColor: Color(0xFF6B46C1),
),
```

And on the Wallet Login screen for users who don't have a wallet yet:

```dart
// In wallet_login_screen.dart
Row(
  children: [
    Text("Don't have a wallet? "),
    GestureDetector(
      onTap: () => Navigator.pushNamed(context, '/auth/signup'),
      child: Text('Create Account', style: TextStyle(fontWeight: FontWeight.bold)),
    ),
  ],
),
```

## Related Files

### Backend
- `server/app/auth/auth_routes.py` — Auth endpoints (social-login, wallet-login, register, refresh, me)
- `server/app/auth/auth_handler.py` — JWT + Firebase verification
- `server/app/auth/dependencies.py` — FastAPI auth deps
- `server/app/routers/wallet_routes.py` — Vultisig CLI wrapper (vultisig() helper function)

### Frontend
- `flutter_app/lib/services/auth_service.dart` — Auth client (login, register, walletLogin)
- `flutter_app/lib/screens/wallet_login_screen.dart` — Wallet login UI
- `flutter_app/lib/screens/signup_screen.dart` — Account creation UI with Vultisig wallet auto-provisioning
