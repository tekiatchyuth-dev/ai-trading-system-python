from .base_agent import BaseAgent, AgentResult, Signal
from brokers.base import MarketSnapshot
from utils.indicators import calculate_sma, calculate_ema
from config import CONFIG


class MovingAverageAgent(BaseAgent):
    """
    Moving Average Agent.
    Detects golden cross / death cross and SMA/EMA alignment.
    """
    name = "Moving Average Agent"

    def __init__(self):
        cfg = CONFIG["agents"]["moving_average"]
        self.weight = cfg.get("weight", 0.20)
        self.sma_fast = cfg.get("sma_fast", 20)
        self.sma_slow = cfg.get("sma_slow", 50)
        self.ema_period = cfg.get("ema_period", 9)

    def analyze(self, market_data: MarketSnapshot) -> AgentResult:
        closes = [c.close for c in market_data.candles]
        ltp = market_data.ltp
        sma20 = calculate_sma(closes, self.sma_fast)
        sma50 = calculate_sma(closes, self.sma_slow)
        ema9 = calculate_ema(closes, self.ema_period)

        price_above_sma20 = ltp > sma20
        price_above_sma50 = ltp > sma50
        golden_cross = sma20 > sma50
        price_above_ema9 = ltp > ema9
        ema9_above_sma20 = ema9 > sma20

        bull_score = (
            (1.0 if price_above_sma20 else 0) +
            (1.0 if price_above_sma50 else 0) +
            (1.5 if golden_cross else 0) +
            (0.5 if price_above_ema9 else 0) +
            (0.5 if ema9_above_sma20 else 0)
        )
        bear_score = (
            (1.0 if not price_above_sma20 else 0) +
            (1.0 if not price_above_sma50 else 0) +
            (1.5 if not golden_cross else 0) +
            (0.5 if not price_above_ema9 else 0) +
            (0.5 if not ema9_above_sma20 else 0)
        )
        total = bull_score + bear_score
        net = (bull_score - bear_score) / total
        confidence = self.clamp(abs(net) * 0.9 + 0.1)

        if net > 0.3:
            signal = Signal.BUY
            reasoning = (f"Golden cross pattern. Price ({ltp:.0f}) > SMA{self.sma_fast} ({sma20:.0f}) > "
                         f"SMA{self.sma_slow} ({sma50:.0f}). EMA{self.ema_period} trending up. Bullish alignment.")
        elif net < -0.3:
            signal = Signal.SELL
            reasoning = (f"Death cross pattern. Price ({ltp:.0f}) below SMA{self.sma_fast} ({sma20:.0f}) "
                         f"and SMA{self.sma_slow} ({sma50:.0f}). Bearish alignment confirmed.")
        else:
            signal = Signal.NEUTRAL
            reasoning = f"Mixed MA signals. Bull: {bull_score:.1f}, Bear: {bear_score:.1f}. No clear directional bias."

        score = confidence if signal == Signal.BUY else (-confidence if signal == Signal.SELL else 0.0)

        return AgentResult(
            agent=self.name, signal=signal,
            confidence=round(confidence, 3), score=round(score, 3),
            reasoning=reasoning,
            metadata={
                "ltp": ltp, "sma20": sma20, "sma50": sma50, "ema9": ema9,
                "golden_cross": golden_cross, "price_above_sma20": price_above_sma20,
                "price_above_sma50": price_above_sma50,
            },
        )
