# Minima Token API Server

## Location
- Server: #1 privseai (185.55.243.225)
- Script: `/root/minima-api/server.py`
- Port: 8766
- Target Minima node: #2 p2p (185.55.240.110:9003)

## Architecture

```
Flutter App → privseai:8766 (FastAPI) → p2p:9003 (Minima MDS) → Minima Node
```

## MDS Password
`privseaipwd`

## How to Start
```bash
cd /root/minima-api && python3 server.py
```

## How to Test
```bash
# Node info
curl http://127.0.0.1:8766/api/info

# Balance
curl http://127.0.0.1:8766/api/balance

# Address
curl http://127.0.0.1:8766/api/address

# Create token (default: LBTT, 1,000,000)
curl -X POST http://127.0.0.1:8766/api/token/create \
  -H "Content-Type: application/json" \
  -d '{"name":"LBTT","amount":1000000,"decimals":0}'

# Send token
curl -X POST http://127.0.0.1:8766/api/token/send \
  -H "Content-Type: application/json" \
  -d '{"tokenid":"0x00...","amount":100,"address":"0x..."}'
```
