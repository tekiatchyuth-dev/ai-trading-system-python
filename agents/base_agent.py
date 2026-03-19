"""
Base agent interface. All agents must inherit this class.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any
from brokers.base import MarketSnapshot


class Signal(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    NEUTRAL = "NEUTRAL"


@dataclass
class AgentResult:
    agent: str
    signal: Signal
    confidence: float      # 0.0 – 1.0
    score: float           # positive = bullish, negative = bearish
    reasoning: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "agent": self.agent,
            "signal": self.signal.value,
            "confidence": round(self.confidence, 4),
            "score": round(self.score, 4),
            "reasoning": self.reasoning,
            "metadata": self.metadata,
        }


class BaseAgent(ABC):
    """
    Plug-and-play agent interface.
    Add new agents without changing any core logic.
    """
    name: str = "BaseAgent"
    weight: float = 1.0

    @abstractmethod
    def analyze(self, market_data: MarketSnapshot) -> AgentResult:
        """
        Analyze market data and return a trading signal.
        Must be overridden by all agent implementations.
        """
        ...

    @staticmethod
    def clamp(value: float, min_val: float = 0.0, max_val: float = 1.0) -> float:
        return max(min_val, min(max_val, value))
