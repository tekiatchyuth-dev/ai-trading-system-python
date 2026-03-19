"""
Abstract broker interface. Implement this to connect any broker.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Candle:
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: int


@dataclass
class MarketSnapshot:
    symbol: str
    ltp: float
    open: float
    high: float
    low: float
    close: float
    volume: int
    change: float
    change_percent: float
    candles: List[Candle]


@dataclass
class OrderResult:
    order_id: str
    symbol: str
    side: str          # BUY / SELL
    quantity: int
    price: float
    status: str
    message: str


class BrokerInterface(ABC):
    """
    Plug-and-play broker adapter base class.
    Implement `get_data` and `place_order` to add a new broker.
    """

    @abstractmethod
    def get_data(self, symbol: str, timeframe: str = "15m", candle_count: int = 50) -> MarketSnapshot:
        """Fetch OHLCV data for a symbol."""
        ...

    @abstractmethod
    def place_order(
        self,
        symbol: str,
        side: str,
        quantity: int,
        order_type: str = "MARKET",
        price: Optional[float] = None,
    ) -> OrderResult:
        """Place a buy/sell order."""
        ...

    @abstractmethod
    def get_ltp(self, symbol: str) -> float:
        """Get last traded price."""
        ...
