# Vultisig Wallet API Integration

## 설치

```bash
npm install -g @vultisig/cli   # v0.24.1
```

## 지갑 생성 (FastVault, 2-of-2 MPC)

```bash
vultisig create fast --two-step --name dada-agent
# Email verification skipped (--two-step)
# Move pending vault to active:
mv /root/.vultisig/pending:*.json /root/.vultisig/vault:*.json
```

## FastAPI 라우터 패턴

```python
# wallet_routes.py
import subprocess, json, os
from fastapi import APIRouter

router = APIRouter(prefix="/wallet")

def vultisig(*args):
    cmd = ["vultisig", "--ci", "--json", f"--vault={VULTISIG_VAULT}"] + list(args)
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30, env=os.environ)
    return json.loads(r.stdout)

@router.get("/balance")
def get_balance():
    return vultisig("balance")
```

## 주요 엔드포인트
| Endpoint | Vultisig CLI | 설명 |
|----------|--------------|------|
| GET /wallet/info | `vultisig vault` | 지갑 메타데이터 |
| GET /wallet/balance | `vultisig balance` | 체인별 잔액 |
| GET /wallet/portfolio | `vultisig portfolio` | USD 포트폴리오 |
| GET /wallet/addresses | `vultisig addresses` | 모든 주소 |
| POST /wallet/send | `vultisig send <chain> <to> <amount>` | 송금 |
| POST /wallet/swap | `vultisig swap <from> <to> <amount>` | 크로스체인 스왑 |

## .env 설정
```ini
VULTISIG_VAULT=dada-agent
VAULT_PASSWORD=dada-agent-vault-pw-2026
VULTISIG_TIMEOUT=30
```

## 활성 체인 (dada-agent)
- Bitcoin (BTC)
- Ethereum (ETH) — `0xC8e8400A7eBBCd82671687C7afF450281cA2dD6e`
- Solana (SOL) — `Hd7cfLn9ECnXp7GV1heqwJ3R569MAq44XnMDcZSSVcun`
- BSC (BNB) — `0xC8e8400A7eBBCd82671687C7afF450281cA2dD6e`
- THORChain (RUNE)
