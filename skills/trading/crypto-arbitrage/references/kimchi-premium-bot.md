# 김치프리미엄 봇 상세 가이드

## 파일 위치
- `/root/turtle-trader/kimchi_bot.py` — 봇 엔진
- `/root/turtle-trader/kimchi_state.json` — 상태 저장
- `/root/turtle-trader/kimchi_trades.csv` — 거래 로그

## Config 설정 (kimchi_bot.py 내부)

```python
cfg = Config(
    entry_threshold=3.0,        # 김프 3% 이상 진입
    exit_threshold=1.0,         # 김프 1% 이하 청산
    trade_amount_usdt=5000,     # 5,000 USDT씩
    dry_run=True,               # 시뮬레이션
    check_interval=60,          # 60초 체크
)
```

## 현재 시세 조회 (API)

### Binance BTC/USDT
```python
curl https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT
```

### Upbit BTC/KRW
```python
curl https://api.upbit.com/v1/ticker?markets=KRW-BTC
```

### USD/KRW 환율
```python
curl https://api.exchangerate-api.com/v4/latest/USD
```

## 김프 계산 공식
```
BTC_USDT_KRW = BTC_USDT × USD_KRW_rate  # 글로벌 가격을 원화로 환산
김프% = (Upbit_BTC_KRW / BTC_USDT_KRW - 1) × 100
```

## 네트워크 속도 비교
| 네트워크 | 소요시간 | 수수료 | 추천 |
|:---------|:---------|:-------|:-----|
| TRC20 (Tron) | 1~2분 | ~$1 | ✅ USDT 전용 |
| SOL (Solana) | 1~5초 | ~$0.01 | ✅ |
| BSC (BNB) | 1~3분 | ~$0.1 | ✅ |
| BTC | 10~60분 | ~$5 | ❌ 느림 |
| ERC-20 | 2~15분 | $10~100 | ❌ 비쌈 |

## 주의사항
- 업비트 입금 정지 시 진입 금지 (먼저 입금 상태 확인)
- 실제 실전 전환 전 최소 1주일 시뮬레이션 필수
- 김프 40%+는 시장 이상징후 — 원인 파악 후 진입
- 업비트 원화 출금 한도 확인 (미인증 500만원/일)
