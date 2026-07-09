"""
Complete Arbitrage Calculator template.

Copy this file to your project, then:
1. Update the config path if needed
2. Verify the price keys match your DataCollector
"""

from config import Config


class ArbitrageCalculator:
    def __init__(self, config: Config):
        self.cfg = config

    def calculate_arbitrage(self, prices):
        """
        Vietnam VND → Bybit P2P USDT buy → Bithumb USDT sell → KRW

        Required price keys:
        - bithumb_usdt_krw: float (Bithumb USDT/KRW price)
        - bybit_p2p_usdt_vnd_buy: float (Bybit P2P cheapest USDT buy price in VND)
        - krw_vnd_rate: float (1 KRW = X VND)
        """
        bithumb = prices.get('bithumb_usdt_krw')
        bybit_buy = prices.get('bybit_p2p_usdt_vnd_buy')
        rate = prices.get('krw_vnd_rate')

        if None in [bithumb, bybit_buy, rate]:
            print("[계산기] 누락된 가격 데이터")
            return None

        # KRW 환산 매수가
        buy_krw = bybit_buy / rate

        # 개당 차익
        profit = bithumb - buy_krw
        pct = (profit / buy_krw) * 100 if buy_krw > 0 else 0.0

        # 수량 기준 수익
        qty = self.cfg.TRADE_AMOUNT_USDT
        gross = profit * qty
        transfer_fee = 1.0 * bithumb   # TRC-20 송금
        exchange_fee = gross * 0.0004   # 거래소 수수료
        net = gross - transfer_fee - exchange_fee

        threshold = self.cfg.ARBITRAGE_THRESHOLD_PERCENT
        should_trade = pct >= threshold

        result = {
            'bithumb_usdt_krw': bithumb,
            'bybit_buy_vnd': bybit_buy,
            'bybit_buy_krw_equiv': round(buy_krw, 2),
            'profit_per_usdt_krw': round(profit, 2),
            'profit_percent': round(pct, 2),
            'gross_profit_krw': round(gross, 0),
            'net_profit_krw': round(net, 0),
            'should_trade': should_trade,
        }

        status = "✅ 진입가능" if should_trade else "❌ 조건미달"
        print(f"[계산기] 빗썸={bithumb} Bybit={buy_krw:.2f} "
              f"차익={profit:.2f}원 ({pct:.2f}%) 순이익={net:,.0f}원 {status}")

        return result

    def calculate_reverse(self, prices):
        """
        Korea KRW → USDT buy → Bybit P2P USDT sell → VND
        """
        bithumb = prices.get('bithumb_usdt_krw')
        bybit_sell = prices.get('bybit_p2p_usdt_vnd_sell')
        rate = prices.get('krw_vnd_rate', 17.7)

        if None in [bithumb, bybit_sell]:
            return None

        sell_krw = bybit_sell / rate
        profit = sell_krw - bithumb
        pct = (profit / bithumb) * 100 if bithumb > 0 else 0.0

        return {
            'direction': 'KRW→USDT→VND',
            'profit_percent': round(pct, 2),
            'should_trade': pct >= self.cfg.ARBITRAGE_THRESHOLD_PERCENT,
        }
