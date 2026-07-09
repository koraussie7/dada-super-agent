---
name: vultisig-wallet
description: Manage and interact with Vultisig multi-party crypto wallet CLI — vault info, balances, sending tokens, addresses, and integration patterns
---

# Vultisig Wallet CLI Management

## When to Use

- Checking Vultisig wallet balances across multiple chains
- Getting wallet addresses for receiving crypto
- Sending tokens from the Vultisig wallet to user addresses
- Integrating Vultisig with blockchain reward systems (watch-to-earn, etc.)
- Managing vaults (switching, renaming, exporting)
- **Evaluating whether Vultisig is the right fit** — Vultisig is a multi-device MPC wallet; for single-server automation with custom tokens, generating Solana keypairs directly via `@solana/web3.js` may be simpler and more reliable (see Pitfalls)

## Installation Check

Vultisig CLI is a Node.js package installed globally:

```bash
# Check if installed
which vultisig
# → /usr/bin/vultisig (symlink to ../lib/node_modules/@vultisig/cli/dist/index.js)

# Check version
vultisig --version
```

## Vault Basics

### List Vaults
```bash
vultisig --ci vaults
```

### Show Active Vault Info
```bash
vultisig --ci info
```

### Switch Vault
```bash
vultisig switch <vaultNameOrId>
```

## Common Operations

All commands use `--ci` for machine-readable JSON output and `--quiet` to strip empty fields.

### Get All Addresses
```bash
vultisig --ci addresses
```
Returns addresses per chain (Solana, Ethereum, Bitcoin, BSC, THORChain, etc.).

### Check Balance
```bash
# All chains
vultisig --ci balance

# Specific chain
vultisig --ci balance Solana
```

### Send Tokens
```bash
# Preview first (no --confirm)
vultisig --ci send Solana <to_address> <amount>

# Execute with confirmation
vultisig --ci send Solana <to_address> <amount> --confirm
```

### View Portfolio (USD Value)
```bash
vultisig --ci portfolio
```

### List Tokens on a Chain
```bash
vultisig --ci tokens Solana
```

## Integration Patterns

### With Custom SPL Token (Server-Side Wallet API)

When Vultisig vault creation is blocked (email OTP, multi-device requirement), use this alternative pattern:

```
Flutter App → FastAPI /wallet/* → Node.js solana-cli.js → Solana RPC
```

1. **Generate Solana keypairs** per user via `@solana/web3.js.Keypair.generate()` (stored as JSON files on server)
2. **Deploy a custom SPL token** using `@solana/spl-token.createMint()` on devnet/testnet/local
3. **Wrap all operations** in a Node.js CLI script that takes commands: `balance`, `send`, `mint`, `create-account`, `info`
4. **Call from Python** via `subprocess.run(["node", "solana-cli.js", cmd, ...args])` — handle the fact that Node may return non-zero exit code even when stdout has valid JSON output (bigint binding warnings on stderr)
5. **Flutter calls server API** — server proxies to Solana

### With Minima DADA_AI Rewards (Dual Run)
When running two parallel blockchain systems:
- Minima DADAPOINT kept operational for existing users
- New rewards issued as Solana SPL DADA tokens
- Flutter wallet shows both balances via different API routes
- Users see a unified wallet experience even though chains are separate

### With Flutter App (DADA-AI Wallet Menu)

**Architecture:**
```
Flutter (VultisigWalletScreen) → HTTP /wallet/* → Python FastAPI (wallet_routes.py)
    → subprocess(["node", "solana-cli.js", ...]) → @solana/web3.js → Solana RPC
```
참조: `references/wallet-routes-fastapi-pattern.md`

**Flutter UI patterns:**
- Gradient header with Vultisig branding (purple → blue)
- DADA balance card (dark gradient, large font)
- Address display with copy-to-clipboard + QR code icon
- Action buttons row: Refresh, Send, Test Reward
- Token info footer (network, decimals, token account)
- Dark theme matching app's design system (#020617 background)

**Server API endpoints** (`/wallet/` prefix):
- `GET /health` — wallet system check
- `POST /user/setup` — generate Solana keypair per user
- `GET /user/{id}/wallet` — wallet info + DADA balance
- `GET /user/{id}/balance` — DADA balance only
- `POST /reward` — mint DADA for watch/ai/relay actions
- `POST /send` — transfer DADA to another address
- `GET /token/info` — DADA SPL token metadata

**Bottom navigation:** Replace `RewardScreen()` with `VultisigWalletScreen()` at the "지갑" index.

**Dual-Run:** Reward issuance hits BOTH `/blockchain/reward` (Minima DADAPOINT) AND `/wallet/reward` (Solana DADA) in parallel.

### With Solana SPL Token (Custom Token Deploy)
참조: `references/solana-test-validator-spl-deployment.md`
- Solana test validator setup via Docker with ulimit fix
- SPL token creation with `@solana/spl-token.createMint()`
- CLI helper pattern (`solana-cli.js`) with balance/send/mint/info
- Python FastAPI subprocess integration

### With Mastodon User Registration (Auto Wallet Creation)

When new Mastodon users sign up, automatically generate a Solana keypair for each user. This bypasses Vultisig's multi-device requirement for per-user wallets.

**Architecture:**
```
User signs up on Mastodon
  → PostgreSQL users + accounts rows created
  → Cron job (every 1m) queries DB for new user IDs
  → Node.js: @solana/web3.js.Keypair.generate()
  → Wallet saved to /root/mastodon-wallets/{account_id}.json
```

**Cron job runs every 1 minute** (no_agent mode) — detects new DB rows, generates keypair, updates state file. Wallets are stored server-side as JSON with secret keys — replace with Vultisig vaults for production.

참조: `references/mastodon-user-wallet-creator.md`

### With External Services
- Vultisig CLI supports AI-powered interaction via `vultisig agent`
- For programmatic access, pipe JSON output and parse with `jq` or Node.js

## Server-Specific Setup (privseai)

```bash
# Active vault location
~/.vultisig/
  ├── activeVaultId.json       # Currently active vault
  ├── vault:*.json             # Vault data (encrypted)
  └── cache/                   # Cached data

# Active vault on this server: "dada-agent"
# Type: fast (DKLS, 2-of-2 threshold)
```

### Known Vault: dada-agent
| Property | Value |
|----------|-------|
| Name | dada-agent |
| Type | fast (DKLS multi-party) |
| Threshold | 2-of-2 |
| Chains | Bitcoin, Ethereum, THORChain, Solana, BSC |
| Solana | `Hd7cfLn9ECnXp7GV1heqwJ3R569MAq44XnMDcZSSVcun` |
| Ethereum | `0xC8e8400A7eBBCd82671687C7afF450281cA2dD6e` |
| BSC | `0xC8e8400A7eBBCd82671687C7afF450281cA2dD6e` |
| Bitcoin | `bc1qgvy0fsmfwzat66f86s2zl78qdas6kuzqr4dj52` |
| THORChain | `thor1sc8ze2wslcr4u2tur65xle08urshvyayrxvvgh` |

## Pitfalls

- **Node.js subprocess return code** — When calling `node solana-cli.js` from Python, Node may return non-zero exit code even when stdout has valid JSON (bigint binding warnings on stderr). FIX: Check stdout for valid JSON before checking return code.
- **Devnet airdrop rate limited** — `requestAirdrop()` returns 429 after ~2 SOL/day. Workaround: use local test validator via Docker for dev; switch to devnet/mainnet for prod.
- **Local test validator on Docker** — Needs `--ulimit nofile=1000000:1000000` or panics with "UnableToSetOpenFileDescriptorLimit". Use `-v` volume for ledger persistence.
- **Dual-run complexity** — Running Minima + Solana in parallel means reward API calls must either duplicate or the Flutter app calls both `/blockchain/reward` and `/wallet/reward`. Track which user wallets are on which chain.
- **User keypair storage** — Server stores Solana keypairs as JSON files in `keys/users/{userId}.json`. This centralizes custody. For production, migrate to per-user Vultisig vaults or let users hold their own keys.
- **--ci flag is critical** — without it, Vultisig tries interactive prompts. Always use `--ci` for automation.
- **Fast vault creation requires email OTP** — `vultisig create fast --two-step` creates a pending vault but CANNOT be activated by renaming files in v0.24.1+.
- **Secure vault requires ≥2 devices** — No single-device offline vault mode exists.
- **Vultisig does not support Minima** — Bridge to Solana/Ethereum first.
- **Fast Vault requires server connectivity** — DKLS signing needs the VultiServer relay.
- **Send is preview-only by default** — must pass `--confirm` to execute.
- **Vault is encrypted locally** — cannot backup without the vault password.
- **Docker compose env file changes** — `docker compose restart` does not reload `.env` file changes. Use `docker compose up -d` to recreate containers with new env vars.
