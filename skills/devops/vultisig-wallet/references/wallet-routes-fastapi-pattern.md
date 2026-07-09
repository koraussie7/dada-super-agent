# FastAPI Wallet Routes Pattern (Server-Side Solana Proxy)

## Architecture

```
Flutter App
    ↓ HTTPS
FastAPI /wallet/*
    ↓ subprocess(["node", "solana-cli.js", cmd, ...args])
Node.js Script
    ↓ @solana/web3.js + @solana/spl-token
Solana RPC (local test validator / devnet / mainnet)
```

## Key File: `wallet_routes.py`

Pattern for a FastAPI router that proxies to Solana via a Node.js CLI helper:

### Imports & Setup

```python
router = APIRouter(prefix="/wallet", tags=["Wallet"])
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOLANA_CLI = "./scripts/solana-cli.js"
KEYS_DIR = os.path.join(BASE_DIR, "keys", "users")
```

### Subprocess Helper (Node.js → Python bridge)

```python
def _solana(*args: str) -> dict:
    """Run solana-cli.js and return parsed JSON."""
    cmd = ["node", SOLANA_CLI] + list(args)
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30, cwd=BASE_DIR)
    # Try stdout first, then stderr (node prints bigint warnings to stderr)
    for output in [r.stdout, r.stderr]:
        if output and output.strip():
            try:
                parsed = json.loads(output.strip())
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                continue
    if r.returncode != 0:
        return {"success": False, "error": (r.stderr or r.stdout or "Unknown error").strip()[:300]}
    return {"success": False, "error": "No JSON output"}
```

### User Keypair Manager

```python
def _get_user_keypair(user_id: str) -> dict:
    """Get or create a Solana keypair for a user."""
    keypath = os.path.join(KEYS_DIR, f"{user_id}.json")
    if os.path.exists(keypath):
        return json.load(open(keypath))
    
    # Generate via node -e inline
    script = 'const kp=require("@solana/web3.js").Keypair.generate();console.log(JSON.stringify({publicKey:kp.publicKey.toBase58(),secretKey:[...kp.secretKey]}));'
    r = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=15, cwd=BASE_DIR)
    if not r.stdout.strip():
        raise HTTPException(500, f"Failed: {r.stderr}")
    data = json.loads(r.stdout.strip())
    
    with open(keypath, "w") as f:
        json.dump(data, f)
    
    # Create ATA
    _solana("create-account", data["publicKey"])
    return data
```

### Endpoint Pattern

All endpoints follow this shape:
1. Validate input with Pydantic models
2. Call `_solana()` or `_get_user_keypair()`
3. Return JSON dict

## Node.js CLI Helper: `solana-cli.js`

Commands: `balance`, `send`, `mint`, `create-account`, `info`

```js
const RPC_URL = process.env.SOLANA_RPC_URL || 'http://127.0.0.1:8899';
```

Each command:
1. Loads token info from `keys/dada-token-info.json`
2. Loads authority keypair from `keys/dada-token-authority.json`
3. Executes Solana transaction
4. Prints JSON to stdout (sole output channel)

## Registering in main.py

```python
from app.routers.wallet_routes import router as wallet_router
app.include_router(wallet_router)
```

## Dual-Run Reward Flow

```python
@router.post("/reward")
async def reward_user(req: RewardRequest):
    keypair = _get_user_keypair(req.user_id)
    points = max(1, req.seconds // {"watch": 15, "ai": 30, "relay": 60}.get(req.action, 60))
    result = _solana("mint", keypair["publicKey"], str(points))
    # Also record in off-chain leaderboard for dual-run:
    # record_points(req.user_id, ..., points)
    return {"success": True, "points_earned": points, "tx_id": result.get("txId")}
```

## .env Configuration

```ini
SOLANA_RPC_URL=http://127.0.0.1:8899
SOLANA_NETWORK=local-testnet
```
