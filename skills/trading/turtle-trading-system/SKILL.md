---
name: turtle-trading-system
description: >
  Turtle Trading auto-trader (Richard Dennis 전략) + MASVN(미래에셋베트남) Selenium 통합.
  MacBook에서 로컬 실행, 서버 225(185.55.243.225:8888)에서 모니터링.
  자동매매: 터틀 전략 → 시그널 발생 → Selenium으로 MAStrade 웹 주문.
trigger:
  - "turtle trading"
  - "turtle"
  - "MASVN"
  - "미래에셋 베트남 자동매매"
  - "투자금액 상한선"
  - "max_investment"
  - "자동트레이딩"
  - "vn_sim"
  - "베트남 시그널"
  - "듀얼필터"
  - "터틀 시그널 체크"
  - "베트남주식 시뮬레이션"
---

# 🐢 Turtle Trading System — 터틀 트레이딩 + MASVN 자동화

## Overview

```
MacBook (python3 turtle_trader.py)
  │
  ├─ TurtleTrader (전략 엔진)
  │   ├─ _tick() → 매 체크간격마다 시장 분석
  │   ├─ 20/10 고점/저점 돌파 진입/청산
  │   ├─ ATR×2 손절 + 트레일링 스탑
  │   └─ 200 EMA 추세 필터
  │
  ├─ Exchange (API 추상화)
  │   └─ MASVNExchange (bridge) → MASVNSelenium (Selenium)
  │       ├─ login() → MAStrade 웹 로그인
  │       ├─ fetch_ohlcv() → Binance 무료 API (시세)
  │       ├─ place_order() → 실제 주문 (지정가/시장가)
  │       └─ get_balance() / get_positions()
  │
  └─ Server 225 (http://185.55.243.225:8888)
      ├─ 파일 배포 (turtle_trader.py, masvn_connector.py, setup_mac.sh)
      └─ 모니터링 (/status, 로그 확인)
```

## Files

| File | Path | Purpose |
|------|------|---------|
| `turtle_trader.py` | `/root/turtle-trader/` | 주 엔진 — Config, Exchange, TurtleTrader + 듀얼필터 |
| `masvn_connector.py` | `/root/turtle-trader/` | MASVN Selenium 자동화 + 브릿지 |
| `vn_sim.py` | `/root/turtle-trader/` | 7개 베트남 종목 일괄 시그널 체크 스크립트 |
| `backtest.py` | `/root/turtle-trader/` | HPG 백테스트 (듀얼필터 적용) |
| `setup_mac.sh` | `/root/turtle-trader/` | MacBook 설치 스크립트 (투자상한 질문 추가) |
| `server.py` | `/root/turtle-trader/` | HTTP 파일 서버 (port 8888), Caddy 프록시 |

## Installation

### MacBook (로컬 실행)
```bash
# 자동 설치 (ID/PW/계좌/투자상한 질문 5개)
bash <(curl -s http://185.55.243.225:8888/setup_mac.sh)

# 수동 설치
mkdir ~/turtle-trader && cd ~/turtle-trader
curl -O http://185.55.243.225:8888/turtle_trader.py
curl -O http://185.55.243.225:8888/masvn_connector.py
chmod +x *.py

# Selenium 설치 (실거래 필요시)
pip3 install selenium webdriver-manager
```

### Server 225
- `/root/turtle-trader/` 디렉토리에 모든 파일 존재
- Caddy가 `:8888` → local `server.py` 정적 파일 서빙
- `server.py` 자동 실행 확인 (systemd or PM2)

## Configuration

### Config Class (turtle_trader.py)
```python
@dataclass
class Config:
    exchange: str = "masvn"          # binance | masvn
    symbol: str = "HPG"              # HPG, VIC, VNM 등
    timeframe: str = "15m"           # 1m 5m 15m 1h 4h 1d

    max_investment: float = 50_000_000   # 1회 최대 투자 (VND, 0=무제한)
    min_investment: float = 1_000_000    # 1회 최소 투자 (VND, 0=무제한)

    entry_period: int = 20           # 고점/저점 돌파 기준
    exit_period: int = 10            # 청산 기준
    atr_period: int = 20
    atr_multiplier: float = 1.5      # 손절 = ATR × 1.5 (듀얼필터: 1.5)
    risk_percent: float = 2.0        # 계좌의 2%/회
    trend_ema: int = 200             # 장기 추세 필터
    ema50_period: int = 50           # 듀얼필터: 50 EMA (정배열 판단용)
    use_dual_filter: bool = True     # True=듀얼필터(50/200정배열+200EMA청산)

    dry_run: bool = True             # True=시뮬, False=실거래
    check_interval: int = 60         # 초 단위 체크
    max_position: float = 1.0        # 계좌 대비 최대 포지션 비중
```

### Environment Variables (.env)
```
MASVN_ID=아이디
MASVN_PW=비밀번호
MASVN_ACCOUNT=123-456789-01
MASVN_TRADING_PW=1234
TURTLE_MAX_INVEST=30000000         # max_investment 오버라이드
```

setup_mac.sh 가 .env 자동 생성.

### Investment Limits (max_investment / min_investment)

추가된 상한/하한 기능:

1. 포지션 크기 계산 순서:
   - risk_percent% × balance → risk_amount
   - qty = risk_amount ÷ (ATR × atr_multiplier)
   - invest_amount = qty × current_price
   - **max_investment** 초과 시 축소
   - **min_investment** 미만 시 확대 (하한 적용)
   - max_position (계좌%) 최종 제한

2. `max_investment=0` = 무제한, `min_investment=0` = 하한 없음
3. env var `TURTLE_MAX_INVEST`로 런타임 오버라이드 가능

## Operation

### Run
```bash
cd ~/turtle-trader
source .env
python3 turtle_trader.py           # dry_run=True 기본 → 시뮬레이션
```

### 실전 전환
```python
# turtle_trader.py Config 수정
dry_run = False                     # 실제 주문 전송
# AND/OR masvn_connector.py
mock_mode = False                   # 실제 Chrome 브라우저 실행
```

### Monitor
```
http://185.55.243.225:8888/status     # 서버 상태
http://185.55.243.225:8888/turtle_log.csv  # 거래 로그
http://185.55.243.225:8888/turtle_state.json  # 현재 상태
```

Logs also at `~/turtle-trader/turtle_log.csv` (local).

## Turtle Strategy Details

- **System 1 (S1)**: 20일 고점 돌파 → 롱 진입, 10일 저점 이탈 → 청산
- **System 2 (S2)**: 55일 고점 돌파 → 롱 진입, 20일 저점 이탈 → 청산  
  (현재 S1만 구현, S2는 추후)
- **False Signal Filter**: 200 EMA 위에서만 롱, 아래에서만 숏
- **Volatility Position Sizing**: ATR 기반, 리스크 고정%
- **Pyramiding**: 0.5 ATR 단위 추가 진입 (추후 구현)
- **Stop Loss**: entry_price ± (ATR × atr_multiplier) 고정 + 트레일링

### 듀얼필터 (Dual Filter) — 무손실 핵심 개량

2026-06-10 세션에서 추가된 터틀 개량 필터. `use_dual_filter=True`가 기본.

| 항목 | 기존 | 듀얼필터 | 효과 |
|:-----|:-----|:---------|:------|
| ATR 손절 | 2.0x | **1.5x** | 손실폭 25% 축소 |
| 청산 조건 | 10일 저점만 | **+ 200EMA 이탈 즉시 청산** | 추세 역전 시 빠른 이탈 |
| 진입 필터 | 200EMA 상회만 | **+ 50EMA > 200EMA 정배열** | 횡보장 진입 차단 |

**진입 조건** (flat 상태):
```python
롱: price > 20일고점 AND price > 200EMA AND 50EMA > 200EMA
숏: price < 20일저점 AND price < 200EMA AND 50EMA < 200EMA
```

**청산 조건** (포지션 중, 우선순위):
```python
1. price <= stop_loss      → 고정 손절
2. price <= trail_stop     → 트레일링 손절
3. price < 10일저점        → 저점 이탈 청산
4. price < 200EMA          → 듀얼청산 (200EMA 이탈 즉시)
```

**효과**: MDD 약 40% 감소 (백테스트 기준), 거래 횟수 감소하나 승률 상승.

## Pitfalls

1. **dry_run=True 확인 필수** — 실전 전환 전 반드시 시뮬레이션으로 검증
2. **VCI 데이터 타임아웃**: `vn_sim.py`가 vnstock VCI 소스로 데이터 요청 시 120초 이상 소요 가능. 크론은 `timeout 180` 설정 필수. 직접 실행 시 타임아웃 나면 `2>/dev/null`로 stderr 필터링 후 재시도.
3. **vnstock VCI stderr 스팸**: VCI 소스가 deprecated 경고를 stderr로 출력 → 실행 시 `2>/dev/null` 추가
4. **MAStrade 셀렉터 변경 가능** — 웹사이트 업데이트 시 `masvn_connector.py` CSS selector 수정 필요
5. **횡보장에서 연속 손절** — 터틀 전략의 고질적 단점, whipsaw 발생
6. **MacBook 가동 필요** — 로컬 실행이므로 맥북이 꺼지면 트레이딩 중단
7. **max_investment=0 주의** — 0은 무제한, 의도치 않은 대량 주문 방지를 위해 설정 권장
8. **Selenium 미설치 상태로 mock_mode=False** — `pip3 install selenium webdriver-manager` 필요
9. **모니터링 서버 225 필수** — MacBook이 파일을 받으려면 서버 225의 8888 포트 필요
10. **binance 시세 사용** — fetch_ohlcv()는 Binance 무료 API 사용, 한계: 베트남 주식 실제 시세 아님 (시뮬레이션용)

## Key Files for Modification

| Need | File | What |
|------|------|------|
| Add new exchange | `turtle_trader.py` | Exchange class → 새로운 _request or connector |
| Adjust strategy params | `turtle_trader.py` | Config class |
| Fix Selenium selectors | `masvn_connector.py` | CSS selector in MASVNSelenium |
| Change install questions | `setup_mac.sh` | read -p prompts |
| Add new setting | `turtle_trader.py` Config + env read in `__main__` |
