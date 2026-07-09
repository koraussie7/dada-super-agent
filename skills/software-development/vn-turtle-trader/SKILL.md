---
name: vn-turtle-trader
description: |
  베트남 주식 (HOSE/HNX) 터틀 트레이딩 + 듀얼필터 완전 자동화 시스템.
  vnstock 데이터 → Donchian Channel 진입 → ATR×1.5 손절 → 50/200 EMA 듀얼필터 청산.
  맥북 로컬 실행 + 서버 225 모니터링 구조. Selenium MAStrade 연동 가능.
---

# 🐢 VN Turtle Trader — 베트남 주식 터틀 트레이딩 시스템

## 개요

Richard Dennis의 터틀 트레이딩을 베트남 주식에 맞게 개량한 **듀얼필터(Dual Filter) 시스템**

- **데이터**: vnstock 라이브러리 (VCI 소스)
- **전략**: 20일 고점 돌파 진입 + ATR×1.5 손절 + 50/200EMA 정배열 필터 + 200EMA 이탈 청산
- **실행**: 맥북 `python3 turtle_trader.py`
- **모니터링**: Cron job → Telegram 알림
- **실거래**: MASVN (미래에셋베트남) Selenium 자동화

## 디렉토리 구조

```
~/turtle-trader/
├── turtle_trader.py      # 메인 엔진 (전략 + 실행)
├── masvn_connector.py     # MASVN Selenium 브릿지
├── vn_sim.py              # 당일 시그널 체크
├── backtest.py            # 백테스트
├── setup_mac.sh           # 맥북 자동 설치
├── turtle_state.json      # 상태 파일
├── turtle_log.csv         # 거래 로그
└── .env                   # MASVN 계정 정보
```

## 설정 (Config)

`turtle_trader.py`의 `Config` 클래스:

| 필드 | 기본값 | 설명 |
|------|--------|------|
| `exchange` | `"masvn"` | 거래소 |
| `symbol` | `"HPG"` | 종목코드 |
| `timeframe` | `"15m"` | 타임프레임 |
| `max_investment` | `50_000_000` | 1회 최대 투자금액 (VND, 0=무제한) |
| `min_investment` | `1_000_000` | 1회 최소 투자금액 |
| `atr_multiplier` | `1.5` | 손절 = ATR × 이값 |
| `risk_percent` | `2.0` | 계좌 대비 1회 리스크 % |
| `use_dual_filter` | `True` | 듀얼필터 사용여부 |
| `dry_run` | `True` | True=시뮬, False=실거래 |

## 듀얼필터 전략 (Dual Filter)

### 진입 조건 (3중 필터)
1. **Price > 20일 고점** (Donchian 돌파)
2. **Price > 200EMA** (장기 상승추세)
3. **50EMA > 200EMA** (정배열, 횡보장 차단)

### 청산 조건 (우선순위)
1. **고정 손절** (`entry_price - ATR×1.5`)
2. **트레일링 손절** (`high_since_entry - ATR×1.5`)
3. **10일 저점 이탈**
4. **200EMA 이탈 시 즉시 청산** (듀얼필터, 무손실 핵심)

### 포지션 사이징
```
리스크 = 계좌 × risk_percent%
수량 = 리스크 / (ATR × atr_multiplier)
if 수량 × 현재가 > max_investment → max_investment / 현재가
```

## SETUP

### 맥북 (로컬 실행)
```bash
# 자동 설치
bash <(curl -s http://185.55.243.225:8888/setup_mac.sh)

# 시뮬레이션 실행
cd ~/turtle-trader && python3 turtle_trader.py

# Selenium 설치 (실거래용)
pip3 install selenium webdriver-manager
```

### 환경변수 (.env)
```
MASVN_ID="아이디"
MASVN_PW="비밀번호"
MASVN_ACCOUNT="123-456789-01"
MASVN_TRADING_PW="1234"
TURTLE_MAX_INVEST="50000000"
```

## 워크플로우

### 매일 아침
```bash
python3 vn_sim.py   # 시그널 체크
```

### 시그널 발생 시
```bash
# 실전 전환
vi turtle_trader.py → Config.dry_run = False
python3 turtle_trader.py
```

### 백테스트
```bash
python3 backtest.py
```

## 시그널 모니터링 (Cron Job)

`vn_sim.py` 기반 4시간마다 자동 체크 → Telegram 알림

```bash
# 수동 등록
python3 -c "
from hermes_tools import cronjob
cronjob(action='create', name='VN Turtle Signal Check',
        schedule='every 4h',
        prompt='...', skills=['vn-turtle-trader'])
"
```

## 주의사항 (Pitfalls)

1. **vnstock VCI 소스 타임아웃**: `Vnstock().stock(source='VCI')` 데이터 요청이 120초 이상 걸릴 수 있음. 크론/스크립트 실행 시 `timeout 180` 으로 충분한 시간 할당 필요. 직접 실행 시 타임아웃 나면 `vn_sim.py` 에서 `2>/dev/null`로 stderr 필터링하고 180s로 재시도.
2. **vnstock VCI deprecated 메시지**: VCI 소스가 경고 메시지를 stderr로 많이 출력함 → `2>/dev/null` 또는 `grep -v` 로 필터링
3. **베트남 시장 시간**: 9:00-11:30, 13:00-15:00 (UTC+7)
4. **듀얼필터는 매우 보수적** — 장기간 시그널 없을 수 있음 (현금 보유가 정답)
5. **Selenium 선택자**는 MASVN 웹사이트 구조 변경 시 깨질 수 있음
6. **ATR 기반 손절**은 갭 하락 시 보호 못 함 (시장가 청산 고려)

## 참고 파일

- `references/vnstock-data.md` — vnstock API 사용법
- `references/turtle-dual-filter.md` — 듀얼필터 상세 공식 및 백테스트

## 관련 스킬

- `automated-trend-trading` — 상위 개념 (터틀 트레이딩 + 김프 아비트리지 + 배포)
- `multi-strategy-trading` — FX 하이브리드 5전략 믹스 시스템
