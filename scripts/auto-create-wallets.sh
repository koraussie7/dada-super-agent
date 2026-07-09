#!/bin/bash
# Auto-create wallets for new Mastodon users
# Runs every minute via cron to catch new registrations

STATE_FILE="/root/.mastodon-wallet-state.json"
WALLET_DIR="/root/mastodon-wallets"
LOG_FILE="/var/log/mastodon-wallet-creator.log"

mkdir -p "$WALLET_DIR"

# Get last processed user ID
LAST_ID=$(python3 -c "
import json
try:
    with open('$STATE_FILE') as f: print(json.load(f).get('last_processed_id', 0))
except: print(0)
")

echo "$(date '+%Y-%m-%d %H:%M:%S') 🔄 Checking new users (last ID: $LAST_ID)..." >> "$LOG_FILE"

# Query new users from Mastodon DB
docker exec mastodon-db-1 psql -U mastodon -d mastodon -t -A -F',' \
  -c "SELECT u.id, u.account_id, u.email, a.username 
      FROM users u JOIN accounts a ON u.account_id = a.id 
      WHERE u.id > $LAST_ID ORDER BY u.id" 2>/dev/null | while IFS=',' read -r uid acct_id email username; do
  if [ -z "$uid" ]; then continue; fi
  
  # Skip if already processed (check state file)
  python3 -c "
import json
try:
    with open('$STATE_FILE') as f: state = json.load(f)
    if $uid in state.get('processed', []): exit(0)
except: pass
exit(1)
" && continue

  echo "$(date '+%Y-%m-%d %H:%M:%S') 📄 Processing: @$username (uid=$uid)" >> "$LOG_FILE"
  
  # Generate wallet
  RESULT=$(node /root/scripts/generate-wallet.js "$acct_id" "$WALLET_DIR" 2>/dev/null)
  PUBKEY=$(echo "$RESULT" | python3 -c "import json,sys; print(json.load(sys.stdin).get('public_key',''))" 2>/dev/null)
  
  if [ -n "$PUBKEY" ]; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') ✅ Wallet for @$username: $PUBKEY" >> "$LOG_FILE"
  else
    echo "$(date '+%Y-%m-%d %H:%M:%S') ❌ Wallet failed for @$username: $RESULT" >> "$LOG_FILE"
  fi
  
  # Update state
  python3 -c "
import json
try:
    with open('$STATE_FILE') as f: state = json.load(f)
except: state = {'last_processed_id': 0, 'processed': []}
state['processed'].append($uid)
state['last_processed_id'] = max(state['last_processed_id'], $uid)
with open('$STATE_FILE', 'w') as f: json.dump(state, f)
"
done

echo "$(date '+%Y-%m-%d %H:%M:%S') ✅ Wallet check done" >> "$LOG_FILE"