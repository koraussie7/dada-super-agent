# Mastodon User Registration → Auto Wallet Creation

## Architecture

New Mastodon users get a Solana keypair generated automatically within 1 minute of signup.

```
User signs up on Mastodon
  → PostgreSQL `users` + `accounts` rows created
  → Cron job (every 1m) queries DB for new user IDs
  → Node.js script: @solana/web3.js.Keypair.generate()
  → Wallet JSON saved to /root/mastodon-wallets/{account_id}.json
  → State file tracks last_processed_id to avoid duplicates
```

## Components

### 1. Wallet Generator (`/root/scripts/generate-wallet.js`)
- Takes `account_id` (Mastodon account ID from `accounts` table) and optional output dir
- Uses `@solana/web3.js.Keypair.generate()` to create keypair
- Outputs JSON: `{ status, account_id, public_key, wallet_file }`
- Idempotent: `status: "exists"` if wallet already present

### 2. Cron Script (`auto-create-wallets.sh`)
- Runs every 1 minute via Hermes cron (no_agent=true)
- Queries Mastodon PostgreSQL via `docker exec mastodon-db-1 psql`
- Joins `users` + `accounts` tables to get new signups
- Calls `generate-wallet.js` for each new user
- State tracking in `/root/.mastodon-wallet-state.json`

### 3. Cron Job Setup
```bash
hermes cron create \
  --name "Mastodon Auto Wallet Creator" \
  --script auto-create-wallets.sh \
  --schedule "every 1m" \
  --no-agent
```

## Database Access
Mastodon DB connect:
- DB: mastodon, User: mastodon, Pass: mastodon_pass_2026
- Host: db (Docker internal) — use `docker exec mastodon-db-1 psql -U mastodon -d mastodon`
- Query: `SELECT u.id, u.account_id, u.email, a.username FROM users u JOIN accounts a ON u.account_id = a.id WHERE u.id > {last_id} ORDER BY u.id`

## Wallet Storage
- Location: `/root/mastodon-wallets/{account_id}.json`
- Format: `{ account_id, public_key, secret_key[], created_at }`
- Centralized custody — for production, migrate to per-user Vultisig vaults

## Pitfalls
- **Docker compose .env changes** — `docker compose restart` does NOT reload env_file; use `docker compose up -d` to recreate containers
- **Wallet generator script** must be in `~/.hermes/scripts/` for cronjob to reference it (absolute paths rejected)
- **trending engagement threshold** — Mastodon's trending algorithm requires engagement from 2+ unique accounts; manual admin-approve via API works after trends scheduler runs
