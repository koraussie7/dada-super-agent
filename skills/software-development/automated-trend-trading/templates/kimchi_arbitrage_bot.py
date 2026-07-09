#!/usr/bin/env python3
"""
🇰🇷 김치프리미엄 아비트리지 봇 템플릿
======================================
전략: 선투입(Pre-positioning) + TRC20 즉시보충
실행: python3 kimchi_arbitrage_bot.py
"""
import os, time, json, urllib.request
from datetime import datetime
from dataclasses import dataclass

@dataclass
class Config:
    entry_threshold: float = 3.0        # 진입 김프 (%)
    exit_threshold: float = 1.0         # 청산 김프 (%)
    trade_amount_usdt: float = 5000     # 회당 거래액
    max_entry_threshold: float = 50.0   # 이상값 필터
    min_profit_usdt: float = 50.0       # 최소 수익
    dry_run: bool = True
    check_interval: int = 60

class MarketData:
    @staticmethod
    def get_btc_prices() -> dict:
        result = {"binance_usdt": 0, "upbit_krw": 0, "krw_usd": 1520.0, "kimchi_pct": 0}
        try:
            req = urllib.request.Request(
                "https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT",
                headers={"User-Agent": "KimchiBot/1.0"})
            result["binance_usdt"] = float(json.loads(
                urllib.request.urlopen(req, timeout=10).read().decode())["price"])
        except Exception as e:
            print(f"  ⚠ Binance: {e}")
        try:
            req = urllib.request.Request(
                "https://api.upbit.com/v1/ticker?markets=KRW-BTC",
                headers={"User-Agent": "KimchiBot/1.0"})
            result["upbit_krw"] = float(json.loads(
                urllib.request.urlopen(req, timeout=10).read().decode())[0]["trade_price"])
        except Exception as e:
            print(f"  ⚠ Upbit: {e}")
        try:
            req = urllib.request.Request(
                "https://api.exchangerate-api.com/v4/latest/USD",
                headers={"User-Agent": "KimchiBot/1.0"})
            result["krw_usd"] = float(
                json.loads(urllib.request.urlopen(req, timeout=10).read().decode())["rates"]["KRW"])
        except:
            pass
        btc_usdt = result["binance_usdt"]
        btc_krw = result["upbit_krw"]
        if btc_usdt > 0 and btc_krw > 0:
            btc_usdt_in_krw = btc_usdt * result["krw_usd"]
            result["kimchi_pct"] = round((btc_krw / btc_usdt_in_krw - 1) * 100, 2)
        return result

class ExchangeSimulator:
    def __init__(self, name, initial_btc=0.0, initial_usdt=10000.0, initial_krw=0.0):
        self.name = name
        self.balance = {"BTC": initial_btc, "USDT": initial_usdt, "KRW": initial_krw}
        self.fee_rate = 0.0005

    def market_sell(self, currency, qty, price):
        if self.balance.get(currency, 0) < qty:
            return {"success": False, "error": "잔고부족"}
        self.balance[currency] -= qty
        received = qty * price * (1 - self.fee_rate)
        return {"success": True, "qty": qty, "received": received}

    def market_buy(self, currency, qty, price):
        usdt_needed = qty * price * (1 + self.fee_rate)
        usdt_key = "USDT" if "USDT" in self.balance else "KRW"
        if self.balance.get(usdt_key, 0) < usdt_needed:
            return {"success": False, "error": f"{usdt_key} 부족"}
        self.balance[usdt_key] -= usdt_needed
        self.balance[currency] = self.balance.get(currency, 0) + qty - qty * self.fee_rate
        return {"success": True, "qty": qty}

if __name__ == "__main__":
    cfg = Config()
    print(f"""
  ╔══════════════════════════════════════╗
  ║  🇰🇷 김프 아비트리지 봇              ║
  ║  선투입 전략 (dry_run={cfg.dry_run}) ║
  ╚══════════════════════════════════════╝
  진입: 김프 ≥ {cfg.entry_threshold}% | 청산: ≤ {cfg.exit_threshold}%
  회당: {cfg.trade_amount_usdt} USDT | 체크: {cfg.check_interval}초
""")
    # Quick test
    data = MarketData.get_btc_prices()
    print(f"  BTC: ${data['binance_usdt']:,.0f} | 업비트: ₩{data['upbit_krw']:,.0f}")
    print(f"  환율: {data['krw_usd']:.2f} | 김프: {data['kimchi_pct']:+.2f}%")
    if data['kimchi_pct'] >= cfg.entry_threshold:
        print(f"  🚀 진입 조건 충족! (김프 {data['kimchi_pct']:+.2f}% ≥ {cfg.entry_threshold}%)")
    elif data['kimchi_pct'] < 0:
        print(f"  🔴 역프 중 — 대기")
    else:
        print(f"  ⏳ 관망 (김프 {data['kimchi_pct']:+.2f}%, 목표 {cfg.entry_threshold}%)")
