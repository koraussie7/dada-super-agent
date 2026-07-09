---
name: crypto-arbitrage
description: USDT/KRW/VND 차익거래 (아비트라지) — P2P 시장과 거래소 간 가격 차이를 이용한 매매 전략
triggers:
  - 사용자가 "차익거래", "아비트라지", "김프", "테더 차이", "VND USDT", "베트남 한국 프리미엄" 등 언급 시
  - 사용자가 "비트코인 환차익", "업비트 USDT P2P", "김치 프리미엄" 관련 질문
  - 사용자가 두 시장 간 가격 차이를 이용한 수익 창출 방법을 물을 때
  - 크론잡 프롬프트에 "USDT 차익거래 체크", "차익거래 체크", "베트남 ↔ 한국", "김치 프리미엄을 계산", "아비트라지" 패턴 등장 시
  - 사용자가 "업비트 USDT/KRW 현재가", "바이낸스 P2P USDT/VND" 같은 구체적 데이터 소스명을 나열할 때
tags:
  - crypto
  - arbitrage
  - usdt
  - korea
  - vietnam
  - p2p
  - kimchi-premium
---

# 크립토 차익거래 (USDT 아비트라지)

## 개요

P2P 시장(베트남 VND)과 거래소(한국 KRW) 간 USDT 가격 차이를 이용한 차익거래.

## 핵심 공식

```
김프(%) = (한국거래소 USDT가 ÷ 글로벌 USDT가) - 1

수익 = 매수한 USDT × 판매가 - (매수원금 + 송금수수료 + 거래소수수료)
```

## 진입 조건

| 조건 | 판단 |
|---|---|
| 김프 5% 이상 | ✅ **강력 진입** |
| 김프 3~5% | ✅ 진입 가능 |
| 김프 0~3% | ❌ 송금비용 이하 |
| 김프 음수(역프) | ❌ 패스 |

**왜 5%인가?** P2P 스프레드(매수-매도 차이) + 송금수수료(TRC-20 ~1$) + 거래소 수수료(0.05%)를 까면 실질 수익이 3% 미만일 때는 의미 없음.

## 경로 (베트남 ↔ 한국)

### 경로 A: VND → USDT → KRW (베트남 USDT 매수 → 한국 매도)
```
베트남 계좌 (VND) → 바이낸스 P2P USDT 매수 → TRC-20 송금 → 업비트/빗썸 USDT 매도 → 원화 출금
```

### 경로 B: KRW → USDT → VND (한국 USDT 매수 → 베트남 매도)
```
한국 계좌 (KRW) → 업비트 USDT 매수 → TRC-20 송금 → 바이낸스 P2P USDT 매도 → VND 수령
```

## 실행 단계

### Step 1: 가격 확인
- **한국**: 업비트 USDT/KRW 현재가 (api.upbit.com)
- **글로벌**: 바이낸스 현물 USDT 또는 CoinGecko
- **베트남 P2P**: 바이낸스 P2P or Bybit P2P USDT/VND 매수/매도가
- **환율**: KRW/VND (약 17.5~18.5 VND/KRW 범위)

### Step 2: 수익 계산 (1,000만원 기준)

```
VN구매USDT = (투입KRW × VND/KRW환율) ÷ P2P매수가
순수USDT = VN구매USDT - 송금수수료(1USDT)
최종KRW = 순수USDT × 한국거래소매도가
순이익 = 최종KRW - 투입KRW
```

### Step 3: 김프 체크
```
글로벌USDT_KRW환산 = 글로벌USDT$ × 원/달러환율
김프율 = (한국거래소가 ÷ 글로벌USDT_KRW환산) - 1
```

### Step 4: 실행 결정
- 김프 5%+ → 전량 진입
- 김프 3~5% → 분할 진입 (50%만)
- 그 외 → 대기

## 실행 시 주의사항

### 네트워크 선택
| 네트워크 | 수수료 | 속도 | 추천 |
|---|---|---|---|
| TRC-20 (트론) | ~0.8~1.2 USDT | 1~3분 | ✅ |
| BEP-20 | ~0.1~0.3 USDT | 1~3분 | ✅ |
| ERC-20 | ~5~15 USDT | 5~30분 | ❌ |

### P2P 판매자 선택 기준
- 완료 거래 1,000건 이상
- 평판 95% 이상
- 판매 한도 50,000,000 VND 이상
- 같은 딜러 지속 거래 → 레이트 네고 가능

### P2P 사기 방지
- 바이낸스 에스크로 시스템 반드시 이용
- USDT 릴리즈 전 송금 확인 화면 캡처
- 텔레그램 직거래 절대 금지

## 위험 요소

| 리스크 | 대책 |
|---|---|
| P2P 사기 | 에스크로 + 평판 높은 딜러 |
| USDT 가격 급락 | 거래소 도착 즉시 시장가 매도 |
| 거래소 출금 제한 | 사전 KYC 완료, 거래 이력 쌓기 |
| 은행 계좌 동결 | 소액 분할 출금 (1회 1,000만원 이하) |
| 세금 문제 | 연 250만원 초과 과세, 거래 기록 보관 |

## 한국거래소 수수료 (2025 기준)
- 업비트: 매수/매도 각 0.05%
- 빗썸: 매수/매도 각 0.04% (VIP 제외)
- 코인원: 매수/매도 각 0.05%

## API Endpoints

### 한국 거래소 (USDT/KRW)
- **Upbit**: `GET https://api.upbit.com/v1/ticker?markets=KRW-USDT`
  - 응답: `data[0].trade_price` (float)
- **Bithumb**: `GET https://api.bithumb.com/v1/ticker?markets=KRW-USDT`
  - 응답: `data[0].trade_price` (float)

### 글로벌 USDT 기준가 (USD)
- **CoinGecko (1순위)**: `GET https://api.coingecko.com/api/v3/simple/price?ids=tether&vs_currencies=usd`
  - 응답: `tether.usd` (float)
  - ⚠️ 일부 환경에서 보안 스캐너(tirith:pip_url_install)에 차단 가능 → Binance로 대체
- **Binance Spot (대체)**: `GET https://api.binance.com/api/v3/ticker/price?symbol=USDTUSDT`
  - 응답: `price` (문자열 → float 변환)
- **OKX (2순위 대체)**: `GET https://www.okx.com/api/v5/market/ticker?instId=USDT-USDT`
  - 응답: `data[0].last` (문자열 → float 변환)

### Binance P2P (USDT/VND)
- **Endpoint**: `POST https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search`
- **Headers**: `Content-Type: application/json`
- **매수가 (가장 싼 판매자)**:
  ```json
  {"page":1,"rows":5,"payTypes":[],"asset":"USDT","fiat":"VND","tradeType":"BUY"}
  ```
  → 응답 `data` 배열에서 `adv.price` 기준 오름차순 정렬 → 최저가 = 매수 가능가

- **매도가 (가장 비싼 구매자)**:
  ```json
  {"page":1,"rows":5,"payTypes":[],"asset":"USDT","fiat":"VND","tradeType":"SELL"}
  ```
  → 응답 `data` 배열에서 `adv.price` 기준 내림차순 정렬 → 최고가 = 매도 가능가

### Bybit P2P (USDT/VND) — 대체
- **Endpoint**: `POST https://api.bybit.com/v5/p2p/item`
- **Headers**: `Content-Type: application/json`
- **매수가 (내가 살 때 = 판매자 기준)**:
  ```json
  {"tokenId":"USDT","currencyId":"VND","side":"SELL","size":"10","page":1}
  ```
  → 응답 `result.items`에서 `price` 오름차순 정렬 → 최저가 = 매수 가능가

- **매도가 (내가 팔 때 = 구매자 기준)**:
  ```json
  {"tokenId":"USDT","currencyId":"VND","side":"BUY","size":"10","page":1}
  ```
  → 응답 `result.items`에서 `price` 내림차순 정렬 → 최고가 = 매도 가능가

### 환율
- **exchangerate-api (1순위)**: `GET https://api.exchangerate-api.com/v4/latest/KRW`
  - VND/KRW = `rates.VND / rates.KRW` (KRW를 1로 환산)
- **open.er-api (대체)**: `GET https://open.er-api.com/v6/latest/KRW`
  - VND/KRW = `rates.VND / rates.KRW`
  - 무료, Rate-Limit 낮음, 단순 조회용으로 충분

## 봇 아키텍처 (Python)

```
DataCollector → ArbitrageCalculator → main loop (collect → calc → decide → sleep)
```

| 파일 | 역할 |
|---|---|
| `config.py` | 임계치, 거래량, API URL, 인터벌 |
| `data_collector.py` | 각 거래소/환율 API 호출 → prices dict |
| `arbitrage_calculator.py` | 스프레드/수수료 계산 → 거래 결정 |
| `main.py` | 루프: 수집 → 계산 → 출력 → 대기 |

상세 코드: `references/arbitrage-bot-code.md` 참고
풀봇 스켈레톤 (DB, Executor, Notifier, Docker): `references/full-bot-skeleton.md` 참고

## 자동 모니터링 설정

크론잡 (cronjob)으로 매일 정해진 시간에 자동 체크 가능:
```yaml
schedule: "0 9,14,21 * * *"  # KST 09:00, 14:00, 21:00
skills: ["crypto-arbitrage"]   # ⚠️ 반드시 크론잡에 skill을 attach하라
```
**중요**: 크론잡 생성 시 `skills=["crypto-arbitrage"]`를 반드시 포함해야 함.
이 skill이 attach되지 않은 크론 실행은 SKILL.md의 [SILENT] 처리 로직, consecutive-failure 추적, known-ranges fallback을 사용할 수 없음.
→ `cronjob(action="update", job_id="...", skills=["crypto-arbitrage"])`로 기존 크론잡에 skill을 추가할 수 있음.

## 리포트 출력 템플릿

크론잡 실행 시 다음 표준 템플릿을 사용하여 일관된 Telegram 스타일 출력을 생성합니다:

- **정상 리포트**: `templates/cron-report.md` → "표준 출력 형식" 참고
- **추정 리포트 (데이터 수집 실패 시)**: `templates/cron-report.md` → "실시간 데이터 수집 실패 시" 참고
- **장애 지속 리포트**: `templates/cron-report.md` → "장애 지속 시" 참고

## 알려진 API 장애 및 대응

### CoinGecko 차단 (tirith:pip_url_install)
Hermes 환경의 보안 스캐너가 CoinGecko URL을 PyPI 패키지로 오탐지하여 차단할 수 있음.
→ **Binance Spot API** (`api.binance.com/api/v3/ticker/price?symbol=USDTUSDT`)로 대체

### exchangerate-api.com 장애
무료 티어의 Rate-Limit이 낮아 간헐적으로 429 응답 발생 가능.
→ **open.er-api.com** (`/v6/latest/KRW`)로 대체 (Rate-Limit 더 관대함)

### SSH 터미널 출력 미반환 (전체 백엔드 장애)
SSH 백엔드에서 모든 명령어의 stdout이 비어있는 경우 (심지어 `echo test`조차 출력 없음):

**증상**: `exit_code: 0`이지만 output이 빈 문자열. `exit_code: 1`도 output 없음.
추가 신호: `write_file`이 `bytes_written: N`을 반환해도 `read_file`이 0바이트 (파일시스템 불일치).

**가능한 원인**: SSH 연결은 성립하나 파이프/채널 출력 캡처가 깨짐. Python 미설치로 `execute_code`도 불가.

**대응 순서 (fast-fail)**:
1. 진단: `echo probe123` 실행 → output 비어있으면 **즉시 모든 터미널 기반 접근 포기** (curl/wget/netcat도 동일하게 출력 없음). 추가 curl 진단은 불필요.
   - `pty=true`도 효과 없음 — PTY 가상화도 동일한 파이프 채널을 사용하므로 출력이 캡처되지 않음.
   - Hermes 백엔드 리스타트 진단: `process(action="kill")`에서 에러 문자열 "Recovered process cannot be killed" 발견 시 백엔드 재시작 상태로 간주. 이전 백그라운드 프로세스 핸들은 모두 무효화됨.
2. 크론 반복 횟수 추정: `session_search(query="crypto-arbitrage 체크 OR SSH 차익거래 OR terminal empty SSH", limit=3)`으로 동일한 크론잡의 이전 실행 이력을 검색. 이전 세션들에서 같은 SSH 장애가 발생했는지 확인하여 `consecutive_failures` 카운트를 추정.
3. 브라우저 대안 시도: `browser_navigate(url)` — 단, 크롬 미설치 시 즉시 포기
4. 대체 도구 시도: `delegate_task` (toolsets=`["web"]`) — `web` 툴셋은 독립적인 HTTP 클라이언트를 제공하지 않음. 서브에이전트도 부모와 동일한 SSH 백엔드 환경을 상속받아 같은 문제를 겪음. SSH 장애를 `delegate_task`로는 우회할 수 없음.
5. 전부 실패 시 → **known-ranges fallback**: SKILL.md 내 알려진 일반적 레인지 활용. 단, 아래 "다중 연속 장애 [SILENT] 처리" 규칙에 따라 크론잡 실행 시엔 [SILENT]로 처리할 수 있음.

**known-ranges fallback 예시 (추정 기반 리포트)**:
```text
업비트 USDT/KRW: 1,300~1,450 (중간값 ~1,380)
글로벌 USDT: $1.00 (stablecoin peg)
김프: 일반적 +2~+5%
P2P USDT/VND: 24,500~26,000 (중간값 ~25,500)
KRW/VND: 17.5~18.5 (중간값 ~18.0)
```
추정 리포트에는 **⚠️ 실시간 가격 확인 불가** 라벨을 붙이고 데이터 수집 문제를 진단 섹션에 명시.
자세한 레인지표는 `references/known-ranges.md` 참고.

**참고**: `delegate_task` 서브에이전트는 부모와 동일한 SSH 백엔드 환경을 상속받으므로 터미널 기반 접근은 같은 문제를 겪음. `web` 툴셋으로는 SSH 장애를 우회할 수 없음.

### 다중 연속 장애 — [SILENT] 처리 (크론잡 전용)

크론잡으로 실행 중인 arbitrage 체크에서, 동일한 인프라 장애(예: SSH 터미널 출력 미반환)가 **2회 연속 동일하게 실패**한 후에는:

0. **연속 실패 횟수 추정**: 터미널 probe가 빈 출력을 반환하면, `session_search(query="USDT 차익거래 체크 OR crypto-arbitrage cron OR USDT 차익거래 (아비트라지) 체크", limit=3)`으로 이전 크론 실행 이력을 확인. 같은 SSH 장애 패턴이 보이면 `consecutive_failures`를 추정 (이전 세션들 중 SSH 장애가 있었던 것 + 현재 실패 = 총 횟수).
   - `session_search`가 빈 결과를 반환하거나 이전 실행 이력을 전혀 찾을 수 없으면 → `consecutive_failures = 1`로 가정 (첫 실행이거나 기록이 남지 않은 첫 장애).
   - `session_search`는 같은 크론 프로필의 세션만 검색하는 것이 아니므로 유사한 패턴의 프롬프트를 가진 다른 세션들도 검색 결과에 포함될 수 있음. 결과 중에서 크론 실행 세션(프롬프트에 "USDT 차익거래 체크" 또는 "crypto-arbitrage" 포함)을 식별하여 카운트.

1. **3번째 연속 동일 실패 → [SILENT] 발행**
   - `[SILENT]`는 메시지 전송을 완전히 생략하므로 사용자에게 불필요한 알림 스팸을 방지함.
   - 조건: (a) 이전 2회 크론 실행도 동일한 원인으로 실패, (b) 장애 근본 원인이 전혀 변하지 않음, (c) 복구 시도 없이 동일한 패턴 반복 중.

2. **복구 감지**:
   - 매 실행마다 `echo probe` 등 빠른 진단은 계속 실행.
   - `echo probe`가 정상 출력을 반환하면 → 즉시 전체 가격 체크 재개 + 정상 리포트 발행.
   - 장애 상태에서 벗어난 첫 실행은 전체 리포트(추정치 아님)를 보냄.

3. **판단 흐름**:
   ```
   probe = terminal("echo probe123")
   if probe.output is empty:
       consecutive_failures++
       if consecutive_failures >= 3:
           emit [SILENT]  # nothing new to report
       elif consecutive_failures == 2:
           emit brief known-ranges report with 장애 안내
       else:
           emit full known-ranges report with 장애 안내
   else:
       consecutive_failures = 0
       fetch live data normally
       emit full live report
   ```

4. **사용자에게 표시할 때**:
   - 첫 실패: 전체 리포트 (추정치 기반) + 장애 진단
   - 두번째 실패: 간략 리포트 + 장애 지속 안내
   - 세번째+: `[SILENT]` (완전 무음). 사용자에게 같은 내용을 반복 전송하지 않음.

프롬프트에 아래 항목 포함:
1. 업비트 USDT 현재가 (KRW)
2. 글로벌 USDT 가격 (USD)
3. 김프 계산
4. 바이낸스 P2P USDT/VND 가격
5. VND/KRW 환율
6. 수익 계산 (1,000만원 기준)
