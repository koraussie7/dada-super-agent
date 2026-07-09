---
name: systematic-trading
description: Algorithmic/systematic trading strategies — Turtle Trading, trend following, breakout, FX hybrid matrix. Vietnamese stock data pipeline, backtesting, risk management.
category: trading
---

# 🐢 Systematic Trading Strategies

## 개요

규칙 기반(Rule-based) 시스템 트레이딩 전략 모음. 터틀 트레이딩 + 듀얼필터 개량, FX 하이브리드 매트릭스(5전략 믹스), 베트남 주식 데이터 파이프라인 포함.

## 전략 목록

### 1. 터틀 트레이딩 + 듀얼필터
- **파일**: `/root/turtle-trader/turtle_trader.py`
- **진입**: 20일 고점 돌파 + 200EMA 상회 + 50>200 정배열
- **청산**: 10일 저점 이탈 OR 200EMA 하회 (듀얼청산)
- **손절**: ATR × 1.5 (기존 2.0→1.5 강화)
- **리스크**: 계좌의 2%/회
- **시뮬레이션**: `python3 vn_sim.py` (7개 종목 체크)

### 2. FX 하이브리드 매트릭스
- **파일**: `/root/turtle-trader/fx_hybrid_matrix.py`
- **5전략 믹스**: 캐리(25%) + 트렌드(30%) + 피보핀바(20%) + 브레이크아웃(15%) + 안티그리드(10%)
- **7중 안전장치**: 시그널강도(≥0.4), 합성점수(≥0.15), 일손실한도($200), 총손실한도($1,500), 포지션제한(≤3), 롤오버회피(21~23UTC), 연속손실감지(4연속→중지)
- **포지션 사이징**: Kelly Criterion × 0.25 (분산계수) + 시그널강도 가중
- **기본**: SL=20pips, TP=40pips (RR 1:2), Max 계좌리스크 15%
- **데이터**: exchangerate-api.com (무료, USD 기준 160개 통화)
- **가중치 변경**: Config 클래스 weight_carry/trend/fib_pin/breakout/grid 조정
- **실행**: `cd /root/turtle-trader && python3 fx_hybrid_matrix.py`

### 3. 백테스트
- **파일**: `/root/turtle-trader/backtest.py`
- HPG 1년치 데이터 기반 거래 시뮬레이션

## 참고 파일
- `references/vnstock-data-pipeline.md` — 베트남 주식 데이터 조회 API
- `references/fx-hybrid-matrix-detail.md` — FX 하이브리드 상세 설정
- `references/turtle-dual-filter.md` — 터틀 듀얼필터 (50/200정배열 + 200EMA청산)

## 베트남 주식 데이터 (vnstock)
```python
from vnstock import Vnstock
stock = Vnstock().stock(symbol='HPG', source='VCI')
df = stock.quote.history(start='2025-06-01', end='2026-06-10')
# df['time'] 컬럼은 "YYYY-MM-DD HH:MM:SS" 형식 → .split(" ")[0] 필요
```

## 크론잡
- 매 4시간: 터틀 시그널 체크
- 매 1시간: FX 하이브리드 분석

## 리스크 규칙
- 1회 최대 투자: 5,000만 VND (max_investment)
- 일일 손실 한도: 계좌의 2%
- 4연속 손실 시 자동 중지
- 동시 포지션 최대 3개
