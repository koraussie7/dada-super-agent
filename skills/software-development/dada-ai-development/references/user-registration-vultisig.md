# User Registration with Auto-Created Vultisig Wallet

## Flow

```
Flutter SignupScreen
    ↓ POST /auth/register { email, password, display_name }
Backend auth_routes.py
    ↓ vultisig create fast --name=<vault> --password=<pw> --email=<email> --two-step
Vultisig CLI → FastVault (2-of-2 MPC)
    ↓ SQLite users table insert
JWT issued (provider: "vultisig")
    ↓ response { access_token, user, vault { addresses } }
Flutter receives wallet addresses + JWT
```

## Backend: `POST /auth/register`

**File:** `server/app/auth/auth_routes.py`

```python
class RegisterRequest(BaseModel):
    email: str
    password: str
    display_name: str = ""

@router.post("/register")
async def register(req: RegisterRequest):
    email = req.email.strip().lower()
    # Validate email format, password length (min 6), duplicate check
    vault_name = f"dada_{email.split('@')[0]}"
    
    # Create Vultisig FastVault
    vault_result = vultisig("create", "fast",
        "--name", vault_name, "--password", req.password,
        "--email", email, "--two-step",
        password=req.password)
    
    # Store user with PBKDF2-SHA256 hashed password
    uid = f"user_{secrets.token_hex(8)}"
    conn.execute("INSERT INTO users (...) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (uid, email, display_name, pw_hash, salt, vault_id, vault_name))
    
    # Issue JWT
    access_token = create_access_token(user_id=uid, provider="vultisig", extra={...})
    
    # Fetch wallet addresses
    addresses = vultisig("addresses", password=req.password)["data"]["addresses"]
    
    return { "access_token": ..., "user": { "uid": ..., "email": ..., "name": ... },
             "vault": { "id": vault_id, "name": vault_name, "addresses": addresses } }
```

## Flutter: AuthService.register()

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
    final data = jsonDecode(resp.body) as Map<String, dynamic>;
    _user = AuthUser(
      uid: data['user']['uid'],
      email: data['user']['email'],
      name: data['user']['name'],
      provider: 'vultisig',
      accessToken: data['access_token'],
    );
    notifyListeners();
    return data;  // contains vault.addresses
  }
  // Handle error from data['detail']
}
```

## Flutter: SignupScreen

**File:** `flutter_app/lib/screens/signup_screen.dart`

Key features:
- Form fields: display name (optional), email, password, confirm password
- Validation: email format, password min 6 chars, passwords match
- Fade-in animation on entry (AnimationController + FadeTransition)
- "Create Account & Wallet" button with loading state
- Success dialog showing wallet addresses per chain (BTC, ETH, SOL, BSC, THOR)
- "Already have an account? Sign In" link → pops back
- Info card: "🔐 Self-Custodial Wallet — 5 chains supported"
- Dark theme styling (#020617 background, #6B46C1 purple accent)

## Signup Entry Points

- Drawer menu: "Create Account" item in "More" category (route: `/auth/signup`)
- Wallet Login screen: "Don't have a wallet? Create Account" link
- DS screen: Full-width Vultisig banner at top + card in Finance section

## DB Schema

```sql
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    display_name TEXT NOT NULL DEFAULT '',
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    vault_id TEXT DEFAULT '',
    vault_name TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
```

Password hashing: PBKDF2-SHA256 with 100,000 iterations, random 16-byte hex salt.
