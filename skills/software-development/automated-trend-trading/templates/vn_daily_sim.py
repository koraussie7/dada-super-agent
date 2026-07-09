#!/usr/bin/env python3
"""
🐢 베트남 주식 터틀 듀얼필터 일일 시뮬레이션
===========================================
매일 아침 실행 → 7개 대형주 시그널 체크
"""
import os, sys, math
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__) or '.')
from vnstock import Vnstock

STOCKS = {
    "HPG": "Hoa Phat Group (철강)",
    "VIC": "Vingroup (부동산)",
    "FPT": "FPT Corp (IT/통신)",
    "VNM": "Vinamilk (유제품)",
    "MSN": "Masan Group (소비재)",
    "VCB": "Vietcombank (은행)",
    "SSI": "SSI Securities (증권)",
}

def calc_indicators(data, entry_p=20, exit_p=10, atr_p=20, trend_ema=200):
    if len(data) < trend_ema:
        return None, None, None, None, None, None, None, None
    closes = [d["close"] for d in data]
    current = data[-1]
    price = current["close"]
    high_entry = max(d["high"] for d in data[-entry_p:])
    low_entry = min(d["low"] for d in data[-entry_p:])
    low_exit = min(d["low"] for d in data[-exit_p:])
    high_exit = max(d["high"] for d in data[-exit_p:])

    def ema(period):
        multiplier = 2 / (period + 1)
        ema_val = sum(closes[:period]) / period
        for c in closes[period:]:
            ema_val = (c - ema_val) * multiplier + ema_val
        return ema_val

    ema200 = ema(trend_ema)
    ema50 = ema(50)

    def atr(period):
        trs = []
        for i in range(-period, 0):
            prev_close = data[i - 1]["close"]
            tr = max(data[i]["high"] - data[i]["low"],
                      abs(data[i]["high"] - prev_close),
                      abs(data[i]["low"] - prev_close))
            trs.append(tr)
        alpha = 1 / period
        rma = sum(trs) / period
        for tr in trs[period:]:
            rma = (tr - rma) * alpha + rma
        return rma

    return price, high_entry, low_entry, low_exit, high_exit, atr(atr_p), ema50, ema200

def main():
    TODAY = datetime.now().strftime("%Y-%m-%d")
    print(f"\n  🐢 베트남 터틀 듀얼필터 — {TODAY}\n")
    print(f"  {'종목':<8} {'가격':>8} {'ATR':>8} {'50EMA':>8} {'200EMA':>8} {'정배열':>6} {'시그널':<20}")
    print(f"  {'─'*8} {'─'*8} {'─'*8} {'─'*8} {'─'*8} {'─'*6} {'─'*20}")

    for sym, name in STOCKS.items():
        try:
            stock = Vnstock().stock(symbol=sym, source='VCI')
            df = stock.quote.history(start='2025-06-01', end=TODAY)
            if len(df) < 220:
                print(f"  ❌ {sym:<6} 데이터 부족 ({len(df)}봉)")
                continue
            records = df[['time','open','high','low','close','volume']].to_dict('records')
            data = []
            for r in records:
                t = str(r["time"]).split(" ")[0]
                data.append({
                    "timestamp": int(datetime.strptime(t, "%Y-%m-%d").timestamp()),
                    "open": float(r["open"]), "high": float(r["high"]),
                    "low": float(r["low"]), "close": float(r["close"]),
                    "volume": float(r["volume"])
                })
            price, high_entry, low_entry, low_exit, high_exit, atr_val, ema50, ema200 = \
                calc_indicators(data)
            if price is None:
                print(f"  ⚠ {sym:<6} 지표 계산 불가")
                continue
            is_uptrend = price > ema200
            is_dual_bull = ema50 > ema200
            is_dual_bear = ema50 < ema200
            signal = "관망"
            if price > high_entry and is_uptrend and is_dual_bull:
                stop = price - (atr_val * 1.5)
                signal = f"✅ 롱진입 손절{stop:.1f}"
            elif price < low_entry and not is_uptrend and is_dual_bear:
                stop = price + (atr_val * 1.5)
                signal = f"🔴 숏진입 손절{stop:.1f}"
            trend = "상승📈" if is_dual_bull else ("하락📉" if is_dual_bear else "횡보➡️")
            print(f"  {sym:<8} {price:>8.1f} {atr_val:>8.2f} {ema50:>8.1f} {ema200:>8.1f} {trend:>6} {signal:<20}")
        except Exception as e:
            print(f"  ❌ {sym:<6} 에러: {e}")

    print(f"\n  🐢 듀얼필터: ATR×1.5 | 50/200 정배열 | 200EMA 청산\n")

if __name__ == "__main__":
    main()
