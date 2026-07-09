# Solana Test Validator + SPL Token Deployment

## Local Test Validator (Docker)

```bash
# Run with proper ulimit (required or it panics)
docker run -d --name solana-test-validator \
  -p 8899:8899 -p 8900:8900 \
  --ulimit nofile=1000000:1000000 \
  -v /root/.solana-test-ledger:/root/solana/test-ledger \
  solanalabs/solana:stable \
  solana-test-validator

# Verify
curl -s -X POST http://127.0.0.1:8899 \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"getHealth"}'
# → {"jsonrpc":"2.0","result":"ok","id":1}
```

## Dependencies

```bash
npm install @solana/web3.js @solana/spl-token @solana/spl-token-metadata
```

## Deploy SPL Token (Node.js)

Full script at `/root/DADA-AI/server/scripts/deploy-dada-token.js`. Key steps:

```javascript
const { Connection, Keypair, LAMPORTS_PER_SOL } = require('@solana/web3.js');
const { createMint, getOrCreateAssociatedTokenAccount, mintTo } = require('@solana/spl-token');

// Setup
const connection = new Connection('http://127.0.0.1:8899', 'confirmed');
const authority = Keypair.generate();

// Fund (on local validator, any amount works)
await connection.requestAirdrop(authority.publicKey, 100 * LAMPORTS_PER_SOL);

// Create token mint
const mint = await createMint(connection, authority, authority.publicKey, null, 9);

// Create token account
const tokenAccount = await getOrCreateAssociatedTokenAccount(
  connection, authority, mint, authority.publicKey
);

// Mint supply
await mintTo(connection, authority, mint, tokenAccount.address, authority, 
  BigInt(1_000_000_000) * BigInt(10 ** 9));
```

## Token Metadata (Name/Symbol)

`@solana/spl-token-metadata` can set name + symbol on-chain. Without it, the token shows as "Unknown" in explorers.

## CLI Helper Pattern

Wrap operations in a Node.js CLI (`solana-cli.js`) with commands:

```
balance <address>       — get DADA token balance
send <to> <amount>      — send DADA tokens from authority
mint <to> <amount>      — mint new DADA to address
create-account <owner>  — create associated token account
info                    — show token mint, authority, supply
```

## Python Integration (FastAPI)

```python
import subprocess, json

def _solana(*args):
    r = subprocess.run(["node", "./scripts/solana-cli.js"] + list(args),
                       capture_output=True, text=True, timeout=30)
    # Try stdout first, then stderr (node prints bigint warnings to stderr)
    for output in [r.stdout, r.stderr]:
        if output and output.strip():
            try:
                return json.loads(output.strip())
            except json.JSONDecodeError:
                continue
    return {"success": False, "error": "No JSON output"}
```

## Switching to Devnet/Mainnet

```bash
# Set env var
export SOLANA_RPC_URL=https://api.devnet.solana.com

# Fund authority (devnet has rate limits — ~2 SOL/day)
# Alternative: https://faucet.solana.com (GitHub auth required)
```
