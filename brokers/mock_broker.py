"""
Mock broker — generates realistic deterministic OHLCV data.
No external API keys required. Perfect for development and backtesting.
"""
import math
import time
import uuid
from typing import Optional
from .base import BrokerInterface, MarketSnapshot, Candle, OrderResult
from utils.logger import get_logger

logger = get_logger(__name__)

SYMBOL_BASE_PRICES = {
    "RELIANCE": 2890, "TCS": 3720, "HDFCBANK": 1680, "INFY": 1550,
    "ICICIBANK": 1240, "HINDUNILVR": 2340, "ITC": 460, "SBIN": 790,
    "BHARTIARTL": 1720, "KOTAKBANK": 1890, "LT": 3480, "AXISBANK": 1120,
    "ASIANPAINT": 2680, "MARUTI": 12400, "SUNPHARMA": 1680, "TITAN": 3280,
    "ULTRACEMCO": 11200, "WIPRO": 480, "NESTLEIND": 2240, "POWERGRID": 340,
    "TECHM": 1480, "NTPC": 380, "HCLTECH": 1680, "BAJFINANCE": 7200,
    "BAJAJFINSV": 1680, "ONGC": 280, "COALINDIA": 480, "JSWSTEEL": 940,
    "TATASTEEL": 168, "ADANIENT": 2480, "ADANIPORTS": 1280, "DIVISLAB": 5200,
    "DRREDDY": 6800, "EICHERMOT": 4900, "GRASIM": 2680, "HDFCLIFE": 680,
    "HEROMOTOCO": 4200, "HINDALCO": 680, "INDUSINDBK": 980, "M_M": 2980,
    "SBILIFE": 1480, "SHRIRAMFIN": 2680, "TATACONSUM": 1080, "TATAMOTORS": 980,
    "TRENT": 5400, "VEDL": 480, "CIPLA": 1480, "APOLLOHOSP": 6800,
    "BPCL": 340, "BRITANNIA": 5200,
    "BANKBARODA": 240, "FEDERALBNK": 180, "IDFCFIRSTB": 80, "PNB": 118,
    "CANBK": 108,
    "NIFTY": 24250, "BANKNIFTY": 52400, "FINNIFTY": 23800, "MIDCPNIFTY": 11200,
}


def _seeded_random(seed: int) -> float:
    x = math.sin(seed) * 10000
    return x - int(x)


def _generate_candles(base_price: float, symbol: str, count: int = 50) -> list:
    candles = []
    price = base_price
    seed_base = sum(ord(c) for c in symbol)
    now = int(time.time())

    for i in range(count, -1, -1):
        r1 = _seeded_random(seed_base + i * 3)
        r2 = _seeded_random(seed_base + i * 3 + 1)
        r3 = _seeded_random(seed_base + i * 3 + 2)

        change_pct = (r1 - 0.5) * 0.02
        open_p = price
        close_p = price * (1 + change_pct)
        high_p = max(open_p, close_p) * (1 + r2 * 0.005)
        low_p = min(open_p, close_p) * (1 - r3 * 0.005)
        volume = int(100_000 + r1 * 5_000_000)
        ts = now - i * 15 * 60

        candles.append(Candle(
            timestamp=str(ts),
            open=round(open_p, 2),
            high=round(high_p, 2),
            low=round(low_p, 2),
            close=round(close_p, 2),
            volume=volume,
        ))
        price = close_p

    return candles


class MockBroker(BrokerInterface):
    """
    Fully functional mock broker with deterministic market data.
    Switch to real broker via config.yaml without changing any agent code.
    """

    def get_data(self, symbol: str, timeframe: str = "15m", candle_count: int = 50) -> MarketSnapshot:
        sym = symbol.upper()
        base = SYMBOL_BASE_PRICES.get(sym)
        if base is None:
            raise ValueError(f"Symbol '{symbol}' not found in mock data.")

        candles = _generate_candles(base, sym, candle_count)
        latest = candles[-1]
        prev = candles[-2]

        change = round(latest.close - prev.close, 2)
        change_pct = round((change / prev.close) * 100, 2)

        return MarketSnapshot(
            symbol=sym,
            ltp=latest.close,
            open=candles[0].open,
            high=max(c.high for c in candles[-20:]),
            low=min(c.low for c in candles[-20:]),
            close=latest.close,
            volume=sum(c.volume for c in candles[-5:]),
            change=change,
            change_percent=change_pct,
            candles=candles,
        )

    def place_order(self, symbol: str, side: str, quantity: int,
                    order_type: str = "MARKET", price: Optional[float] = None) -> OrderResult:
        ltp = self.get_ltp(symbol)
        fill_price = price if price and order_type == "LIMIT" else ltp
        logger.info(f"[PAPER TRADE] {side} {quantity} {symbol} @ {fill_price}")
        return OrderResult(
            order_id=str(uuid.uuid4())[:8],
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=fill_price,
            status="COMPLETE",
            message="Paper trade executed successfully",
        )

    def get_ltp(self, symbol: str) -> float:
        data = self.get_data(symbol)
        return data.ltp
