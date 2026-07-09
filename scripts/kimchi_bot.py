#!/usr/bin/env python3
"""
🇰🇷 김치프리미엄 아비트리지 봇 — Kimchi Premium Arbitrage Bot
============================================================
전략: 선투입(Pre-positioning) + TRC20 즉시보충
      "보내지 말고, 먼저 팔아라"

실행: python3 kimchi_bot.py
"""

import os, sys, time, json, hmac, hashlib, urllib.request, urllib.error
from datetime import datetime
from dataclasses import dataclass, field
from typing import Optional

# ═══════════════════════════════════════════
# 설정
# ═══════════════════════════════════════════

@dataclass
class Config:
    # ── 김프 임계값 ──
    entry_threshold: float = 3.0       # 진입: 김프 ≥ 3%
    exit_threshold: float = 1.0        # 청산: 김프 ≤ 1%
    max_entry_threshold: float = 50.0  # 김프 너무 높으면 이상값 무시

    # ── 자금 ──
    trade_amount_usdt: float = 5000    # 회당 거래 USDT (선투입분)
    max_position_usdt: float = 10000   # 최대 동시 포지션
    min_profit_usdt: float = 50.0      # 최소 수익 (수수료 감안)

    # ── 거래소 API (환경변수 권장) ──
    upbit_access_key: str = ""         # os.getenv("UPBIT_ACCESS_KEY")
    upbit_secret_key: str = ""         # os.getenv("UPBIT_SECRET_KEY")
    binance_api_key: str = ""          # os.getenv("BINANCE_API_KEY")
    binance_secret_key: str = ""       # os.getenv("BINANCE_SECRET_KEY")

    # ── 실행 ──
    check_interval: int = 60           # 체크 간격(초)
    dry_run: bool = True               # True=시뮬, False=실전
    use_external_api: bool = False     # True=UPbit/Binance API (실전)
    log_file: str = "kimchi_trades.csv"

    # ── 텔레그램 알림 ──
    telegram_token: str = ""
    telegram_chat_id: str = ""


# ═══════════════════════════════════════════
# 환율/시세 조회 (무료 API)
# ═══════════════════════════════════════════

class MarketData:
    """Binance + Upbit 공개 API — API 키 불필요"""

    @staticmethod
    def get_btc_prices() -> dict:
        """BTC 시세 조회"""
        result = {"binance_usdt": 0, "upbit_krw": 0, "krw_usd": 1520.0, "kimchi_pct": 0}

        # 바이낸스 BTC/USDT
        try:
            req = urllib.request.Request(
                "https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT",
                headers={"User-Agent": "KimchiBot/1.0"})
            resp = urllib.request.urlopen(req, timeout=10)
            data = json.loads(resp.read().decode())
            result["binance_usdt"] = float(data["price"])
        except Exception as e:
            print(f"  ⚠ 바이낸스 조회 실패: {e}")

        # 업비트 BTC/KRW
        try:
            req = urllib.request.Request(
                "https://api.upbit.com/v1/ticker?markets=KRW-BTC",
                headers={"User-Agent": "KimchiBot/1.0"})
            resp = urllib.request.urlopen(req, timeout=10)
            data = json.loads(resp.read().decode())
            result["upbit_krw"] = float(data[0]["trade_price"])
        except Exception as e:
            print(f"  ⚠ 업비트 조회 실패: {e}")

        # USD/KRW 환율
        try:
            req = urllib.request.Request(
                "https://api.exchangerate-api.com/v4/latest/USD",
                headers={"User-Agent": "KimchiBot/1.0"})
            resp = urllib.request.urlopen(req, timeout=10)
            data = json.loads(resp.read().decode())
            result["krw_usd"] = float(data["rates"]["KRW"])
        except:
            print(f"  ⚠ 환율 조회 실패, 기존값 유지")

        # 김프 계산
        btc_usdt = result["binance_usdt"]
        btc_krw = result["upbit_krw"]
        if btc_usdt > 0 and btc_krw > 0:
            btc_usdt_in_krw = btc_usdt * result["krw_usd"]
            result["kimchi_pct"] = round((btc_krw / btc_usdt_in_krw - 1) * 100, 2)

        return result

    @staticmethod
    def get_ticker_usdt(symbol: str = "BTC") -> dict:
        """바이낸스 24hr 티커"""
        try:
            req = urllib.request.Request(
                f"https://api.binance.com/api/v3/ticker/24hr?symbol={symbol}USDT",
                headers={"User-Agent": "KimchiBot/1.0"})
            resp = urllib.request.urlopen(req, timeout=10)
            return json.loads(resp.read().decode())
        except:
            return {}


# ═══════════════════════════════════════════
# 거래 실행 (시뮬레이션)
# ═══════════════════════════════════════════

class ExchangeSimulator:
    """시뮬레이션 거래소 — dry_run 전용"""

    def __init__(self, name: str, initial_btc: float = 0.0, initial_usdt: float = 10000.0,
                 initial_krw: float = 0.0):
        self.name = name
        self.balance = {
            "BTC": initial_btc,
            "USDT": initial_usdt,
            "KRW": initial_krw,
        }
        self.fee_rate = 0.0005  # 0.05%
        self.trades = []

    def get_balance(self, currency: str) -> float:
        return self.balance.get(currency, 0.0)

    def market_sell(self, currency: str, qty: float, price: float) -> dict:
        """시장가 매도"""
        if currency not in self.balance or self.balance[currency] < qty:
            return {"success": False, "error": "잔고 부족"}
        
        fee = qty * self.fee_rate
        received = qty * price * (1 - self.fee_rate)
        
        self.balance[currency] -= qty
        if price > 0:  # 가격 있을 때만 수익 계산
            self.trades.append({
                "action": "SELL",
                "currency": currency,
                "qty": qty,
                "price": price,
                "fee": fee,
                "received": received,
            })
        
        return {"success": True, "qty": qty, "price": price, "received": received, "fee": fee}

    def market_buy(self, currency: str, qty: float, price: float) -> dict:
        """시장가 매수"""
        usdt_needed = qty * price * (1 + self.fee_rate)
        usdt_key = "USDT" if "USDT" in self.balance else "KRW"
        
        if self.balance.get(usdt_key, 0) < usdt_needed:
            return {"success": False, "error": f"{usdt_key} 잔고 부족"}
        
        fee = qty * self.fee_rate
        self.balance[usdt_key] -= usdt_needed
        self.balance[currency] = self.balance.get(currency, 0) + qty - fee
        
        self.trades.append({
            "action": "BUY",
            "currency": currency,
            "qty": qty,
            "price": price,
            "fee": fee,
            "cost": usdt_needed,
        })
        
        return {"success": True, "qty": qty, "price": price, "cost": usdt_needed, "fee": fee}


# ═══════════════════════════════════════════
# 김프 아비트리지 엔진
# ═══════════════════════════════════════════

class KimchiArbitrageBot:
    def __init__(self, config: Config):
        self.cfg = config
        self.market = MarketData()
        self.exchanges = {}
        self.state = self._load_state()
        self.log("BOT", "김프 아비트리지 봇 시작")

    def _load_state(self) -> dict:
        try:
            with open("kimchi_state.json") as f:
                return json.load(f)
        except:
            return {
                "position": "flat",        # flat | hedged
                "entry_kimchi": 0.0,
                "btc_qty": 0.0,
                "upbit_sold_qty": 0.0,
                "binance_bought_qty": 0.0,
                "entry_time": "",
                "realized_pnl": 0.0,
                "total_trades": 0,
            }

    def _save_state(self):
        with open("kimchi_state.json", "w") as f:
            json.dump(self.state, f, indent=2)

    def log(self, tag: str, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        print(f"  [{ts}][{tag}] {msg}")
        try:
            with open(self.cfg.log_file, "a") as f:
                f.write(f"{datetime.now().isoformat()},{tag},{msg}\n")
        except:
            pass

    def init_exchanges(self):
        """시뮬레이션 거래소 초기화 — 업비트에 BTC 선투입, 바이낸스에 USDT 선투입"""
        if self.cfg.dry_run and not self.exchanges:
            self.exchanges["upbit"] = ExchangeSimulator(
                name="업비트", initial_btc=0.2, initial_krw=100_000_000)
            self.exchanges["binance"] = ExchangeSimulator(
                name="바이낸스", initial_usdt=20000.0)

            print(f"""
  ╔══════════════════════════════════════════╗
  ║  🇰🇷 김치프리미엄 아비트리지 봇           ║
  ║  선투입 전략: "보내지 말고 먼저 팔아라"   ║
  ╚══════════════════════════════════════════╝

  📊 시뮬레이션 자금 (dry_run=True)
  ─────────────────────────────────────
  업비트:   BTC 0.2개 + KRW 1억원
  바이낸스: USDT 20,000
  ─────────────────────────────────────
  진입: 김프 ≥ {self.cfg.entry_threshold}%
  청산: 김프 ≤ {self.cfg.exit_threshold}%
  회당: {self.cfg.trade_amount_usdt} USDT
""")

    def check_kimchi(self) -> dict:
        """김프 체크"""
        data = self.market.get_btc_prices()
        if data["kimchi_pct"] == 0:
            return data

        self.log("시세", f"BTC ${data['binance_usdt']:,.0f} | 업비트 ₩{data['upbit_krw']:,.0f} | "
                        f"환율 {data['krw_usd']:.2f} | 김프 {data['kimchi_pct']:+.2f}%")
        return data

    def should_enter(self, kimchi_pct: float) -> bool:
        """진입 조건"""
        return (self.state["position"] == "flat"
                and kimchi_pct >= self.cfg.entry_threshold
                and kimchi_pct <= self.cfg.max_entry_threshold)

    def should_exit(self, kimchi_pct: float) -> bool:
        """청산 조건"""
        return (self.state["position"] == "hedged"
                and kimchi_pct <= self.cfg.exit_threshold)

    def execute_arbitrage(self, market_data: dict):
        """
        아비트리지 실행 — 핵심 로직

        업비트: BTC 매도 (프리미엄 가격) → 원화 확보
        바이낸스: BTC 매수 (글로벌 가격) → USDT로
        """
        kimchi = market_data["kimchi_pct"]
        btc_price_binance = market_data["binance_usdt"]
        btc_price_upbit = market_data["upbit_krw"]
        krw_usd = market_data["krw_usd"]

        btc_qty = self.cfg.trade_amount_usdt / btc_price_binance
        expected_profit = self.cfg.trade_amount_usdt * (kimchi / 100)
        expected_profit_after_fees = expected_profit - (self.cfg.trade_amount_usdt * 0.001 * 2)

        if expected_profit_after_fees < self.cfg.min_profit_usdt:
            self.log("스킵", f"예상수익 ${expected_profit_after_fees:.2f} < 최소 ${self.cfg.min_profit_usdt:.2f}")
            return

        if self.cfg.dry_run:
            upbit = self.exchanges.get("upbit")
            binance = self.exchanges.get("binance")

            if not upbit or not binance:
                return

            print(f"""
  {'═'*55}
  🚀 아비트리지 실행!
  {'═'*55}
  업비트 BTC 매도: {btc_qty:.4f}개 @ ₩{btc_price_upbit:,.0f}
     → 수취: ₩{btc_qty * btc_price_upbit:,.0f}
  바이낸스 BTC 매수: {btc_qty:.4f}개 @ ${btc_price_binance:,.0f}
     → 지불: ${btc_qty * btc_price_binance:,.0f} (₩{btc_qty * btc_price_binance * krw_usd:,.0f})
  {'─'*55}
  예상 차익: ${expected_profit:.2f} (수수료 후 ${expected_profit_after_fees:.2f})
  {'═'*55}
""")
            # 시뮬레이션 실행
            sell_result = upbit.market_sell("BTC", btc_qty, btc_price_upbit)
            buy_result = binance.market_buy("BTC", btc_qty, btc_price_binance)

            if sell_result.get("success") and buy_result.get("success"):
                self.state["position"] = "hedged"
                self.state["entry_kimchi"] = kimchi
                self.state["btc_qty"] = btc_qty
                self.state["entry_time"] = datetime.now().isoformat()
                self.state["total_trades"] += 1
                self.log("진입✅", f"김프 {kimchi:+.2f}% 포지션 헤지 완료")

        else:
            # 실전 모드 — 실제 API 호출
            self.log("실전", "실전 모드 — API 연동 필요")
            # TODO: Upbit API + Binance API 연동
            pass

        self._save_state()

    def unwind_arbitrage(self, market_data: dict):
        """
        포지션 청산 — 김프가 줄어들면 반대매매

        업비트: BTC 매수 (원화로)
        바이낸스: BTC 매도 (USDT 받음)
        → 이후 TRC20 USDT로 업비트 보충
        """
        kimchi = market_data["kimchi_pct"]
        btc_price_binance = market_data["binance_usdt"]
        btc_price_upbit = market_data["upbit_krw"]

        btc_qty = self.state["btc_qty"]

        if self.cfg.dry_run:
            upbit = self.exchanges.get("upbit")
            binance = self.exchanges.get("binance")

            if not upbit or not binance:
                return

            print(f"""
  {'═'*55}
  🔄 포지션 청산! 김프 {kimchi:+.2f}%
  {'═'*55}
  업비트 BTC 매수: {btc_qty:.4f}개 @ ₩{btc_price_upbit:,.0f}
  바이낸스 BTC 매도: {btc_qty:.4f}개 @ ${btc_price_binance:,.0f}
""")
            buy_result = upbit.market_buy("BTC", btc_qty, btc_price_upbit)
            sell_result = binance.market_sell("BTC", btc_qty, btc_price_binance)

            if buy_result.get("success") and sell_result.get("success"):
                entry_val_krw = self.state["entry_kimchi"]
                exit_pnl = btc_qty * btc_price_binance * (1 - 0.0005) - \
                           (self.cfg.trade_amount_usdt * (1 + entry_val_krw/100))
                
                self.state["realized_pnl"] += exit_pnl
                self.state["position"] = "flat"
                self.state["btc_qty"] = 0
                
                ent_kr = self.state.get("entry_kimchi", 0)
                pnl_usdt = self.cfg.trade_amount_usdt * ((kimchi - ent_kr) / 100)
                self.state["realized_pnl"] += pnl_usdt
                self.state["btc_qty"] = 0.0
                self.state["position"] = "flat"

                self.log("청산✅", f"김프 {kimchi:+.2f}% 포지션 청산 PnL: ${pnl_usdt:.2f}")
                
        self._save_state()

    def run(self):
        """메인 루프"""
        self.init_exchanges()

        print(f"  ⏰ 체크 간격: {self.cfg.check_interval}초")
        print(f"  💰 진입: 김프 ≥ {self.cfg.entry_threshold}% | 청산: ≤ {self.cfg.exit_threshold}%")
        print(f"  {'🔬 시뮬레이션' if self.cfg.dry_run else '⚡ 실전 모드'}")
        print()

        while True:
            try:
                data = self.check_kimchi()
                kimchi = data["kimchi_pct"]

                if self.should_enter(kimchi):
                    self.execute_arbitrage(data)
                elif self.should_exit(kimchi):
                    self.unwind_arbitrage(data)

                # 포지션 상태 표시
                pos_icon = "🔒" if self.state["position"] == "hedged" else "🔓"
                pnl_str = f" | 누적 PnL: ${self.state['realized_pnl']:.2f}" if self.state["realized_pnl"] != 0 else ""
                print(f"  {pos_icon} 상태: {self.state['position']}{pnl_str}")
                print()

                time.sleep(self.cfg.check_interval)

            except KeyboardInterrupt:
                print("\n  🛑 봇 종료")
                self._save_state()
                break
            except Exception as e:
                print(f"  ❌ 에러: {e}")
                import traceback; traceback.print_exc()
                time.sleep(30)


# ═══════════════════════════════════════════
# 메인
# ═══════════════════════════════════════════

if __name__ == "__main__":
    cfg = Config(
        entry_threshold=3.0,
        exit_threshold=1.0,
        trade_amount_usdt=5000,
        dry_run=True,
    )

    # 환경변수 오버라이드
    cfg.upbit_access_key = os.getenv("UPBIT_ACCESS_KEY", "")
    cfg.upbit_secret_key = os.getenv("UPBIT_SECRET_KEY", "")

    mode = "🔬 시뮬레이션" if cfg.dry_run else "⚡ 실전 매매"
    print(f"""
  ╔══════════════════════════════════════════╗
  ║     🇰🇷 김치프리미엄 아비트리지 봇        ║
  ║     Pre-positioning + TRC20             ║
  ╚══════════════════════════════════════════╝

  [전략: 선투입]
  업비트에 BTC 선보유 → 김프 발생 시 먼저 매도
  바이낸스에서 동시 매수 → 차익 확정
  이후 TRC20 USDT로 업비트 보충

  [파라미터]
  • 진입: 김프 ≥ {cfg.entry_threshold}%
  • 청산: 김프 ≤ {cfg.exit_threshold}%
  • 회당: {cfg.trade_amount_usdt} USDT

  [실행 정보]
  • 모드: {mode}
  • 체크: {cfg.check_interval}초마다
""")

    # CSV 로그 헤더
    if not os.path.exists(cfg.log_file):
        with open(cfg.log_file, "w") as f:
            f.write("timestamp,tag,message\n")

    bot = KimchiArbitrageBot(cfg)
    bot.run()
