"""
Zerodha (Kite Connect) broker adapter.
Install: pip install kiteconnect

Set credentials in config/config.yaml → broker.zerodha
"""
from typing import Optional
from .base import BrokerInterface, MarketSnapshot, Candle, OrderResult
from config import CONFIG
from utils.logger import get_logger

logger = get_logger(__name__)


class ZerodhaBroker(BrokerInterface):
    """
    Zerodha Kite Connect adapter.
    Requires `pip install kiteconnect` and valid API credentials.
    """

    def __init__(self):
        try:
            from kiteconnect import KiteConnect
        except ImportError:
            raise ImportError("Install kiteconnect: pip install kiteconnect")

        cfg = CONFIG["broker"]["zerodha"]
        self.kite = KiteConnect(api_key=cfg["api_key"])
        self.kite.set_access_token(cfg["access_token"])
        logger.info("Zerodha broker initialized.")

    def get_data(self, symbol: str, timeframe: str = "15m", candle_count: int = 50) -> MarketSnapshot:
        from datetime import datetime, timedelta
        interval_map = {"1m": "minute", "5m": "5minute", "15m": "15minute",
                        "30m": "30minute", "1h": "60minute", "1d": "day"}
        interval = interval_map.get(timeframe, "15minute")
        to_date = datetime.now()
        from_date = to_date - timedelta(days=5)

        instrument_token = self._get_token(symbol)
        records = self.kite.historical_data(instrument_token, from_date, to_date, interval)[-candle_count:]

        candles = [
            Candle(
                timestamp=str(r["date"]),
                open=r["open"], high=r["high"], low=r["low"],
                close=r["close"], volume=r["volume"],
            )
            for r in records
        ]
        latest = candles[-1]
        prev = candles[-2]
        change = round(latest.close - prev.close, 2)
        return MarketSnapshot(
            symbol=symbol.upper(),
            ltp=latest.close,
            open=candles[0].open,
            high=max(c.high for c in candles[-20:]),
            low=min(c.low for c in candles[-20:]),
            close=latest.close,
            volume=sum(c.volume for c in candles[-5:]),
            change=change,
            change_percent=round((change / prev.close) * 100, 2),
            candles=candles,
        )

    def place_order(self, symbol: str, side: str, quantity: int,
                    order_type: str = "MARKET", price: Optional[float] = None) -> OrderResult:
        from kiteconnect import KiteConnect
        transaction = self.kite.TRANSACTION_TYPE_BUY if side == "BUY" else self.kite.TRANSACTION_TYPE_SELL
        params = dict(
            tradingsymbol=symbol, exchange=self.kite.EXCHANGE_NSE,
            transaction_type=transaction, quantity=quantity,
            order_type=self.kite.ORDER_TYPE_MARKET if order_type == "MARKET" else self.kite.ORDER_TYPE_LIMIT,
            product=self.kite.PRODUCT_MIS,
        )
        if price:
            params["price"] = price
        order_id = self.kite.place_order(variety=self.kite.VARIETY_REGULAR, **params)
        return OrderResult(order_id=str(order_id), symbol=symbol, side=side,
                           quantity=quantity, price=price or 0, status="PLACED", message="Order placed")

    def get_ltp(self, symbol: str) -> float:
        token = self._get_token(symbol)
        quote = self.kite.ltp([f"NSE:{symbol}"])
        return quote[f"NSE:{symbol}"]["last_price"]

    def _get_token(self, symbol: str) -> int:
        instruments = self.kite.instruments("NSE")
        for inst in instruments:
            if inst["tradingsymbol"] == symbol.upper():
                return inst["instrument_token"]
        raise ValueError(f"Instrument token not found for {symbol}")
