# User SSH Key Creation & Distribution — Reference

## Scenario: User Has No SSH Keys

When the user reports:
- "I can't SSH in from my Mac/Windows — no keys"
- "Please send me the SSH key"
- "내 Mac에서 접속이 안 돼요 — 키가 없어요"

## Step-by-Step

### 1. Check the Network Situation First

Before creating keys, determine WHY the user can't connect:

```bash
# On the control server:
echo "=== Tailscale network ==="
tailscale status
echo "=== Server public IP ==="
curl -s ifconfig.me
echo "=== Listening SSH ports ==="
ss -tlnp | grep -E ':22 |:2222 '
```

**Possible causes and solutions:**

| Symptom | Likely Cause | Solution |
|:--------|:-------------|:---------|
| Timeout (no response) | User not on same network / VPN / Tailscale | Install Tailscale on user's machine |
| Connection refused | Wrong port / SSH not running | Check port: `nmap -p 2222 <server-ip>` |
| Permission denied (publickey) | Key not in authorized_keys | Add user's key |
| Permission denied (password) | Password auth disabled | Must use key |

### 2. Generate Key

```bash
# Generate a key with a descriptive comment
ssh-keygen -t ed25519 -C "<machine-name>-user" -f /tmp/user_ssh_key -N ""
# Examples: "macbook-air", "windows-work", "danang-iphone"

# Verify
cat /tmp/user_ssh_key.pub
```

### 3. Distribute to All Servers

```bash
PUBKEY=$(cat /tmp/user_ssh_key.pub)

# List all known servers
SERVERS=(
  "privseai:root@100.92.78.41:2222"
  "p2p:root@100.116.169.93:2222"
  "vps-6fc99282:ubuntu@100.87.68.4:2222"
)

for entry in "${SERVERS[@]}"; do
  LABEL="${entry%%:*}"
  CREDS="${entry#*:}"
  USER="${CREDS%@*}"
  HOST="${CREDS#*@}"
  HOST="${HOST%:*}"
  PORT="${CREDS##*:}"

  echo "→ $LABEL ($HOST:$PORT)"

  # Check if key already exists
  EXISTS=$(ssh -p $PORT -o StrictHostKeyChecking=no -o PasswordAuthentication=no \
    "$USER@$HOST" "grep -c '$PUBKEY' ~/.ssh/authorized_keys 2>/dev/null || echo 0" 2>&1)

  if echo "$EXISTS" | grep -qE '^[1-9]'; then
    echo "  ✅ Already present"
  else
    ssh -p $PORT -o StrictHostKeyChecking=no "$USER@$HOST" \
      "echo '$PUBKEY' >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys" 2>&1
    echo "  ✅ Added"
  fi
done
```

### 4. Verify All Servers

```bash
for entry in "${SERVERS[@]}"; do
  LABEL="${entry%%:*}"
  CREDS="${entry#*:}"
  USER="${CREDS%@*}"
  HOST="${CREDS#*@}"
  HOST="${HOST%:*}"
  PORT="${CREDS##*:}"

  RESULT=$(ssh -p $PORT -o StrictHostKeyChecking=no -o PasswordAuthentication=no \
    "$USER@$HOST" "hostname" 2>&1)
  if [ $? -eq 0 ]; then
    echo "✅ $LABEL — $RESULT"
  else
    echo "❌ $LABEL — $RESULT"
  fi
done
```

### 5. Deliver Private Key to User

```bash
# Send via MEDIA: path in Telegram response
MEDIA:/tmp/user_ssh_key

# Clean up from control server
rm -f /tmp/user_ssh_key /tmp/user_ssh_key.pub
```

### 6. Provide Ready-Made SSH Config

```sshconfig
# ~/.ssh/config — paste this into your terminal
Host privseai
    HostName 100.92.78.41
    Port 2222
    User root
    IdentityFile ~/.ssh/id_ed25519_mac
    StrictHostKeyChecking no

Host p2p
    HostName 100.116.169.93
    Port 2222
    User root
    IdentityFile ~/.ssh/id_ed25519_mac
    StrictHostKeyChecking no

Host vps
    HostName 100.87.68.4
    Port 2222
    User ubuntu
    IdentityFile ~/.ssh/id_ed25519_mac
    StrictHostKeyChecking no
```

### 7. User-Side Setup Instructions

```bash
# 1. Save the downloaded key
mv ~/Downloads/user_ssh_key ~/.ssh/id_ed25519_mac
chmod 600 ~/.ssh/id_ed25519_mac

# 2. Paste SSH config (from above)
# 3. Connect!
ssh privseai
```

## Security Notes

- **Always warn:** "이 개인키는 비밀번호와 같습니다. 공유하지 마세요."
- Recommend user runs `ssh-keygen` locally after first connection to create their own key
- Delete private key from control server after delivery
- If Tailscale is an option, recommend it over key delivery via messaging
