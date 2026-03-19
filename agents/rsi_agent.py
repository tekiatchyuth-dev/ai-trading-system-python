from .base_agent import BaseAgent, AgentResult, Signal
from brokers.base import MarketSnapshot
from utils.indicators import calculate_rsi
from config import CONFIG


class RSIAgent(BaseAgent):
    """
    RSI (Relative Strength Index) Agent.
    Generates BUY signals on oversold conditions and SELL on overbought.
    """
    name = "RSI Agent"

    def __init__(self):
        cfg = CONFIG["agents"]["rsi"]
        self.weight = cfg.get("weight", 0.20)
        self.period = cfg.get("period", 14)
        self.oversold = cfg.get("oversold_threshold", 30)
        self.overbought = cfg.get("overbought_threshold", 70)

    def analyze(self, market_data: MarketSnapshot) -> AgentResult:
        closes = [c.close for c in market_data.candles]
        rsi = calculate_rsi(closes, self.period)

        if rsi < self.oversold:
            signal = Signal.BUY
            confidence = self.clamp((self.oversold - rsi) / self.oversold * 1.5)
            reasoning = f"RSI at {rsi:.1f} is deeply oversold (< {self.oversold}). Strong bullish reversal expected."
        elif rsi < 40:
            signal = Signal.BUY
            confidence = self.clamp((40 - rsi) / 40)
            reasoning = f"RSI at {rsi:.1f} is in oversold territory. Moderate bullish signal."
        elif rsi > self.overbought:
            signal = Signal.SELL
            confidence = self.clamp((rsi - self.overbought) / (100 - self.overbought) * 1.5)
            reasoning = f"RSI at {rsi:.1f} is deeply overbought (> {self.overbought}). Bearish reversal likely."
        elif rsi > 60:
            signal = Signal.SELL
            confidence = self.clamp((rsi - 60) / 40)
            reasoning = f"RSI at {rsi:.1f} is in overbought territory. Mild bearish signal."
        else:
            signal = Signal.NEUTRAL
            confidence = 0.30
            reasoning = f"RSI at {rsi:.1f} is in neutral zone (40–60). No clear directional signal."

        score = confidence if signal == Signal.BUY else (-confidence if signal == Signal.SELL else 0.0)

        return AgentResult(
            agent=self.name,
            signal=signal,
            confidence=round(confidence, 3),
            score=round(score, 3),
            reasoning=reasoning,
            metadata={
                "rsi": rsi,
                "oversold": rsi < self.oversold,
                "overbought": rsi > self.overbought,
                "zone": "oversold" if rsi < 40 else ("overbought" if rsi > 60 else "neutral"),
            },
        )
