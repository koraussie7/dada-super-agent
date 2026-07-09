---
name: automated-trend-trading
description: Build and operate automated trend-following trading systems (Turtle Trading engine, Donchian breakout, dual EMA filter, ATR risk sizing). Covers exchange connectors (MASVN Selenium bridge), position sizing with investment caps, and MacBook + server deployment.
---

# Automated Trend Trading System

## When to Use

- User asks to build/modify an automated trading bot
- User mentions "turtle trading", "터틀 트레이딩", "추세추종", "Donchian", "마틴게일"
- User wants to connect to MASVN (미래에셋베트남), Binance, or similar exchanges
- User needs position sizing with risk management + absolute investment caps
- Task involves MacBook local execution + server monitoring

## Architecture

```
turtle_trader.py (엔진 + 루프)
├── Config (모든 파라미터를 dataclass로 선언)
├── Exchange
│   ├── fetch_ohlcv() — Binance 무료 API 또는 MASVN 브릿지
│   ├── fetch_balance() — 잔고 조회
│   └── create_order() — 주문 실행
├── TurtleTrader (전략 엔진)
│   ├── _tick() — 5분/1분마다 실행
│   ├── _calc_position_size() — 리스크 기반 포지션 사이징
│   ├── 지표: _highest, _lowest, _sma, _ema, _atr
│   └── 매매: _open_long/Short, _close_long/Short
└── masvn_connector.py (별도 모듈)
    └── MASVNSelenium — Selenium 웹 자동화 로그인/주문
```

## Core Strategy: Turtle Trading + Dual Filter

### Entry
```
20일 고점 돌파 AND 가격 > 200EMA (상승 추세)
AND (듀얼필터 ON) 50EMA > 200EMA (정배열)
```

### Exit (4중 방어)
```
1. 고정 손절: ATR × 1.5 (기존 터틀 2.0 → 듀얼필터 1.5)
2. 트레일링 손절: 고점 - ATR×1.5
3. 저점 청산: 10일 저점 이탈
4. 듀얼청산: 200EMA 이탈 즉시 (무손실 핵심)
```

### Position Sizing (우선순위 순)
```
1. risk_percent% × 계좌잔고 = 리스크 금액
2. 수량 = 리스크 금액 ÷ (ATR × atr_multiplier)
3. max_investment 초과 시 → 상한 적용
4. min_investment 미만 시 → 하한 적용
5. max_position (계좌 % 제한) → 최종 캡
```

## Config Template

```python
@dataclass
class Config:
    # 거래소
    exchange: str = "masvn"        # masvn | binance | upbit
    symbol: str = "HPG"            # HPG (Hoa Phat) / VIC / VNM
    timeframe: str = "15m"         # 1m 5m 15m 1h 4h 1d

    # 투자금액 제한 (VND)
    max_investment: float = 50_000_000   # 0 = 무제한
    min_investment: float = 1_000_000    # 0 = 무제한

    # 전략 파라미터
    entry_period: int = 20
    exit_period: int = 10
    atr_period: int = 20
    atr_multiplier: float = 1.5    # 듀얼필터: 1.5
    risk_percent: float = 2.0
    trend_ema: int = 200
    ema50_period: int = 50
    use_dual_filter: bool = True   # 50/200 정배열 + 200EMA 청산

    # 실행
    dry_run: bool = True           # True=시뮬 only
    check_interval: int = 60       # 초
    max_position: float = 1.0
```

## MASVN Exchange Connector

MASVN(미래에셋베트남)은 공개 REST API가 없으므로 **Selenium 웹 자동화**로 우회.

### 구조
```
MASVNExchange (브릿지)
├── fetch_ohlcv() → Binance 무료 API (시세는 외부)
├── connect()     → MASVNSelenium.login()
├── fetch_balance() → Selenium 잔고 긁어오기
└── create_order()  → Selenium으로 웹 주문
```

### 중요 설정
- `mock_mode=True` (기본): 브라우저 안 띄움
- `headless=True`: 백그라운드 실행
- ChromeDriver는 webdriver-manager로 자동 관리

### Pitfalls
- MAStrade 웹은 React SPA — 로딩 대기 필수 (time.sleep 3~5초)
- 로그인 성공 확인: URL에 "login" 문자열이 없어야 함
- 거래비밀번호 팝업 처리 필요
- 셀렉터는 site 구조 변경 시 깨짐 → 정기적 점검 필요

## MacBook Deployment

### 설치
```bash
bash <(curl -s http://SERVER:8888/setup_mac.sh)
```
스크립트가 묻는 질문: MASVN ID/PW/계좌/거래PW + 최대투자금액

### 실행
```bash
cd ~/turtle-trader
python3 turtle_trader.py          # 시뮬레이션
# 또는
export TURTLE_MAX_INVEST=30000000
python3 turtle_trader.py
```

### 실전 전환
1. `pip3 install selenium webdriver-manager`
2. `Config.dry_run = False`
3. 환경변수 설정: `MASVN_ID`, `MASVN_PW`, `MASVN_ACCOUNT`, `MASVN_TRADING_PW`

## Vietnamese Stock Daily Simulation

Use `vnstock` to screen 7 major Vietnamese stocks each morning before market open.

### Quick Run
```bash
cd ~/turtle-trader
pip install vnstock
python3 vn_daily_sim.py
```

### Output Example
```
  🐢 베트남 터틀 듀얼필터 — 2026-06-10

  종목       가격      ATR    50EMA   200EMA   정배열 시그널
  HPG      23,600    0.37    24.2    23.8    상승📈 관망
  VIC     193,200    9.51   196.0   140.2    상승📈 관망
  FPT      73,700    2.29    75.3    86.4    하락📉 관망
  ...
```

### Included Stocks
HPG (철강), VIC (부동산), FPT (IT), VNM (유제품),
MSN (소비재), VCB (은행), SSI (증권) — 7개 대형주

### Data Source
- **vnstock** library → VNDIRECT (VCI) API
- Daily OHLCV only (no intraday in free tier)
- 1 year of history available
- See `references/vnstock-data-api.md` for full details

## Template: vn_daily_sim.py

Copy `templates/vn_daily_sim.py` to your project directory to run daily simulations.
The template includes the full Turtle Trading + Dual Filter logic against real
Vietnamese stock market data from the VNDIRECT API.

## Signal Monitoring with Cron Jobs

Use Hermes cron scheduler for periodic signal checks. Pattern:

```bash
hermes cron create \
  --name "VN Turtle Signal Check" \
  --schedule "every 4h" \
  --prompt "Run /root/turtle-trader/vn_sim.py and report signals" \
  --skill automated-trend-trading
```

### Cron Job Template (create via API)

```
action: create
name: 베트남 터틀 시그널 체크
schedule: every 4h
enabled_toolsets: [terminal, file]
skills: [automated-trend-trading]
prompt: Run vn_sim.py, check all 7 stocks for entry signals, report only if changed.
```

Delivery is auto-routed to the origin chat. When no signal is detected, send a minimal
"시그널 없음. 현금 보유 중." to avoid noise.

## Kimchi Premium Arbitrage

### Strategy: Pre-positioning ("보내지 말고 먼저 팔아라")

A **zero-timing-risk** approach to Korea's Kimchi Premium:

```
1. 선투자: 업비트에 BTC 보유 + 바이낸스에 USDT 보유
2. 김프 ≥ 3% 발생 시 즉시:
   업비트: BTC 매도 (프리미엄 가격) → 차익 확정
   바이낸스: BTC 매수 (글로벌 가격) → 헤지 완료
3. 이후 TRC20 USDT로 업비트 보충 (1분)
4. 김프 ≤ 1% 청산: 반대매매
```

### Key Insight

송금 리스크를 없애는 방법 = **보내지 말고 먼저 팔아라**
- 송금 시간(10~60분) 동안 김프 증발 리스크 → 선투입으로 완전 제거
- TRC20(1분, 수수료 ~$1)으로 보충하면 다음 기회 준비 완료

### Architecture

```python
KimchiArbitrageBot
├── MarketData         # Binance + Upbit 공개 API (무료)
│   ├── get_btc_prices()   # BTC 시세 + USD/KRW 환율
│   └── get_ticker_usdt()  # 24hr 티커
├── ExchangeSimulator  # dry_run 전용
│   ├── market_sell()
│   ├── market_buy()
│   └── fee_tracking
└── KimchiArbitrageBot
    ├── check_kimchi()       # 60초마다 김프 체크
    ├── should_enter()       # 김프 ≥ 3%
    ├── execute_arbitrage()  # 업비트 매도 + 바이낸스 매수
    ├── unwind_arbitrage()   # 김프 ≤ 1% 청산
    └── state persistence    # kimchi_state.json
```

### Config Template

```python
@dataclass
class Config:
    entry_threshold: float = 3.0       # 진입 김프 (%)
    exit_threshold: float = 1.0        # 청산 김프 (%)
    trade_amount_usdt: float = 5000    # 회당 거래 USDT
    max_entry_threshold: float = 50.0  # 이상값 필터
    min_profit_usdt: float = 50.0      # 최소 수익
    dry_run: bool = True
    check_interval: int = 60
```

### Deployment

```bash
# 시뮬레이션
cd ~/turtle-trader && python3 kimchi_bot.py

# 실전 (API 키 필요)
export UPBIT_ACCESS_KEY="..."
export UPBIT_SECRET_KEY="***"
# Config.dry_run = False
python3 kimchi_bot.py
```

### Pitfalls

1. **환율 오차**: USD/KRW 실시간 환율이 김프 계산에 결정적 — exchangerate-api.com 사용
2. **업비트 입금 정지**: 변동성 급등 시 입출금 중단 가능 — 사전 상태 확인 필수
3. **네트워크 선택**: TRC20(Tron) = 1분, ERC-20 = 10분+ — 반드시 TRC20 사용
4. **원화 출금 한도**: 미인증 1회 100만원 — 대량 거래 시 인증 필요
5. **Travel Rule**: 100만원 이상 출금 시 거래소 간 이동 제한
6. **역프 현상**: 김프가 음수(-)면 전략 무효 — 포지션 반대로 진입하지 말 것

### Historical Kimchi Premium Stats (2025-11 ~ 2026-06)

| 기간 | 평균 김프 | 최고 | 3%+ 발생률 |
|:-----|:---------|:-----|:----------|
| 2025-11~2026-01 | -22% (역프) | -5% | 거의 없음 |
| 2026-02~2026-03 | -3% | +12% | 드물게 |
| 2026-04~2026-05 | +14% | +32% | 높음 |
| 2026-06 | +38% | +48% | 매우 높음 |

See `references/kimchi-arbitrage.md` for full historical breakdown and risk analysis.

## Server Monitoring

Caddy 프록시로 상태 서빙:
```
SERVER:8888/
├── turtle_trader.py     # 엔진 소스
├── masvn_connector.py   # MASVN 자동화
├── setup_mac.sh         # 설치 스크립트
├── vn_sim.py            # 당일 시그널 체크
├── kimchi_bot.py        # 김프 아비트리지
├── backtest.py          # 백테스트
└── status               # 상태 엔드포인트
```

## References

- `references/turtle-trading-dual-filter.md` — 듀얼필터 상세 공식 및 백테스트
- `references/vnstock-data-api.md` — 베트남 주식 데이터 API (vnstock)
- `references/position-sizing-formulas.md` — 포지션 사이징 공식 모음
- `references/deployment-checklist.md` — 맥북/서버 배포 체크리스트
- `references/kimchi-arbitrage.md` — 김프 아비트리지 상세 분석 (리스크, 극복방안, 통계)

## Templates

- `templates/vn_daily_sim.py` — 베트남 주식 일일 시뮬레이션 템플릿 (vnstock 데이터 사용)
- `templates/kimchi_arbitrage_bot.py` — 김프 아비트리지 봇 템플릿 (선투입 전략)

## Scripts

- `scripts/deploy_mac.sh` — 맥북 자동 설치 스크립트

## Related Skills

- `multi-strategy-trading` — FX 하이브리드 5전략 믹스 시스템 (캐리+트렌드+피보핀바+브레이크아웃+안티그리드)
- `vn-turtle-trader` — 베트남 주식 전용 터틀 트레이딩 (specialized child skill)

> **Note**: `vn-turtle-trader` is a specialized child skill under this umbrella. Most general turtle trading content lives here; `vn-turtle-trader` covers Vietnam-specific implementation (vnstock, MASVN). Check that skill when the user asks about Vietnamese stocks specifically.
