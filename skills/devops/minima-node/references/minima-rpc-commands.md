# Minima RPC Commands Reference

## Connection Details

| Parameter | Value |
|-----------|-------|
| RPC URL | `https://<host>:9005/` |
| Auth | HTTP Basic Auth, username: `minima` |
| Content-Type | `text/plain` |
| Method | POST |

## Command Reference

### Node Info
```
status              → {"version","uptime","chain":{"block":N},"network":{"rpc":{"enabled":true}}}
```

### Token Balances
```
balance             → {"response":[{"token":"Minima","confirmed":"999999999.99"},{"token":{"name":"DADA_AI"},"confirmed":"10000000000","tokenid":"0x51F4A2..."}]}
```

### Address Management
```
newaddress          → {"response":{"address":"0x...","miniaddress":"Mx...","track":true,"total":N}}
```

### Token Operations
```
# Send tokens (NAMED PARAMETERS — NOT positional!)
send address:0x<hex> amount:<N> tokenid:0x<tokenid>

# Create token
tokencreate name:DADA_AI amount:10000000000

# Send Minima coin (0x00 = Minima native)
send address:0x<hex> amount:100 tokenid:0x00
```

### RPC Configuration
```
# Enable/configure RPC
rpc enable:true ssl:true password:<password>

# Check if RPC is active
status → look for "rpc":{"enabled":true,"port":9005}
```

## Docker-to-Host Connectivity Test

```bash
# 1. Find the gateway IP for the container's network
docker inspect <container> --format '{{json .NetworkSettings.Networks}}'

# 2. Test RPC from container
docker exec <container> bash -c \
  'curl -sk -u minima:<pw> "https://<gateway_ip>:9005/" \
   -H "Content-Type: text/plain" -d "status"'

# 3. If connection times out, check:
ufw status                # Port 9005 must be ALLOW
ufw allow 9005/tcp        # If not, add rule
iptables -L DOCKER -n     # Check for DROP rules
```

## DADA_AI Token Details

| Field | Value |
|-------|-------|
| Name | DADA_AI |
| Token ID (primary) | `0x51F4A2CDB46F814C755931991294BCEB7D2827F931D399C19B33FE83C9B1F9EE` |
| Supply | 10,000,000,000 (100억) |
| Chain | Minima Testnet (1.0.47-TEST.16) |
| Secondary Token ID | `0x167DBE0B801F5409E5D4D9257AE632086915A4CABBC7AE1479F32E5FDE399FFC` |
