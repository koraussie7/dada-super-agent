# DADA_AI Token — HTTP RPC Integration & Docker Networking

## HTTP RPC (Port 9005)

Minima RPC is available on port 9005 via HTTP Basic Auth.

### Authentication
- **Username**: `minima` (hardcoded by Minima)
- **Password**: As set via `rpc enable:true ssl:true password:<pw>`
- **Content-Type**: `text/plain`
- **Method**: POST

```bash
curl -sk -u minima:privseaipwd 'https://127.0.0.1:9005/' \
  -H 'Content-Type: text/plain' \
  -d 'balance'
```

### Key RPC Commands (named parameter format)

```
send address:0x<hex> amount:100 tokenid:0x<tokenid>
newaddress
balance
status
tokencreate name:DADA_AI amount:10000000000
```

> **IMPORTANT**: The RPC `send` command uses **named parameters**:
> `send address:<addr> amount:<n> tokenid:<id>`
> This is DIFFERENT from the tmux console format which uses positional args:
> `send <addr> <n> <tokenname>`

## Docker Container → Host Connectivity

When Minima runs on the host and the app runs in a Docker container:

### Problem
The container cannot reach the host's port 9005 via `127.0.0.1` or the default `172.17.0.1` gateway.

### Fix

1. **Find the correct Docker gateway IP:**
   ```bash
   docker inspect <container> --format '{{json .NetworkSettings.Networks}}'
   # → Look for "Gateway": "172.20.0.1"
   ```

2. **Open UFW port 9005:**
   ```bash
   ufw allow 9005/tcp
   # Verify: ufw status
   ```

3. **Test from container:**
   ```bash
   docker exec <container> bash -c \
     'curl -sk -u minima:<pw> "https://<gateway_ip>:9005/" \
      -H "Content-Type: text/plain" -d "status"'
   ```

## PHP Service Layer

See `software-development/minima-blockchain-integration` skill for the PHP Laravel service pattern, including:

- `MinimaRpcService` — HTTP RPC client class
- `DadaRewardService` — watch-to-earn reward calculation and dispatch
- Database migrations for `dada_rewards` and `user_minima_addresses` tables
- Hook point in `ForYouFeedController@recordImpression`

## Token Details

| Field | Value |
|-------|-------|
| Token Name | DADA_AI |
| Primary Token ID | `0x51F4A2CDB46F814C755931991294BCEB7D2827F931D399C19B33FE83C9B1F9EE` |
| Supply | 10,000,000,000 |
| Secondary Token ID | `0x167DBE0B801F5409E5D4D9257AE632086915A4CABBC7AE1479F32E5FDE399FFC` |
| Secondary Supply | 10,000,000 |
| Server | 185.55.240.110 (p2p) |
| RPC Port | 9005 |
| RPC Auth | Basic: `minima` / `privseaipwd` |
