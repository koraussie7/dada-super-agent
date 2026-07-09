---
name: crypto-arbitrage
description: Crypto arbitrage strategies — Kimchi Premium (김치프리미엄), cross-exchange, funding rate, triangular arbitrage. Pre-positioning, TRC20 replenishment, risk management.
category: trading
---

# 🇰🇷 Crypto Arbitrage Strategies

## 전략 개요

김프(김치프리미엄) = 한국 거래소(업비트/빗썸) 가격이 해외 거래소(바이낸스)보다 높은 현상. 선투입(Pre-positioning) 전략으로 송금 리스크 제로에 가깝게 차익 실현 가능.

## 핵심 원칙: "보내지 말고 먼저 팔아라"

```
송금 리스크 해결 = 양쪽 거래소에 자산을 미리 두고 동시 반대매매
TRC20(1분)으로 보충 → 송금 리스크 사실상 해결
```

## 전략 목록

### 1. 김치프리미엄 아비트리지 (kimchi_bot.py)
- **위치**: `/root/turtle-trader/kimchi_bot.py`
- **진입**: 김프 ≥ 3.0%
- **청산**: 김프 ≤ 1.0%
- **회당**: 5,000 USDT
- **모드**: dry_run=True (시뮬레이션) / False (실전)
- **핵심**: 선투입(Pre-positioning) — 양쪽 거래소에 자산 미리 배치, 동시 반대매매

### 2. FX 하이브리드 매트릭스 (fx_hybrid_matrix.py) 🔥
- **위치**: `/root/turtle-trader/fx_hybrid_matrix.py`
- 5개 외환 전략을 가중치로 믹스하여 무손실 이익극대화
- **프리셋 가중치**: 캐리(25%) + 트렌드(30%) + 피보핀바(20%) + 브레이크아웃(15%) + 안티그리드(10%)
- **스코어링**: 각 전략 점수 × 가중치 → 합성점수 → 방향 투표
- **포지션 사이징**: Kelly Criterion × 0.25 분산계수 (SL 20pips, TP 40pips = RR 1:2)
- **실행**: `cd /root/turtle-trader && python3 fx_hybrid_matrix.py`
- **크론잡**: 매 1시간

### 3. 펀딩비 아비트리지
- 현물 매수 + 선물 숏 → 펀딩비 수취
- 연 10~40% (시장 상황 따라)
- 필요: Binance 현물+선물 계정

### 4. 삼각 아비트리지
- 한 거래소 내 3개 코인 순환
- 경로: USDT → BTC → ETH → USDT
- 수익률 0.1~0.5%/loop
- Python 봇 자동화 필수

## 참고 파일
- `references/kimchi-premium-bot.md` — 김프 봇 상세 설정/실행법
- `references/kimchi-history-scan.md` — 6개월 히스토리 분석 결과
- `references/terra-wallet-recovery.md` — Terra Station 암호화된 지갑 복구 (QR → CryptoJS)

## 리스크 관리
- 7중 안전장치 (시그널강도, 합성점수, 일손실한도, 총손실한도, 포지션제한, 롤오버회피, 연속손실감지)
- Kelly Criterion × 0.25 분산계수
- TRC20 네트워크 사용 (1분 컨펌, 수수료 ~$1)

## 실행
```bash
cd /root/turtle-trader && python3 kimchi_bot.py
```

## 크론잡
- 매 30분: 김프 체크 (시그널 생기면 Telegram 알림)
