from .base_agent import BaseAgent, AgentResult, Signal
from brokers.base import MarketSnapshot
from config import CONFIG


class VolumeAgent(BaseAgent):
    """
    Volume Analysis Agent.
    Detects institutional activity through volume anomalies and buy/sell pressure.
    """
    name = "Volume Agent"

    def __init__(self):
        cfg = CONFIG["agents"]["volume"]
        self.weight = cfg.get("weight", 0.15)
        self.vol_threshold = cfg.get("volume_threshold", 1.5)

    def analyze(self, market_data: MarketSnapshot) -> AgentResult:
        candles = market_data.candles
        if len(candles) < 10:
            return AgentResult(agent=self.name, signal=Signal.NEUTRAL, confidence=0.2,
                               score=0.0, reasoning="Insufficient data for volume analysis.")

        avg_volume = sum(c.volume for c in candles[-20:]) / 20
        current_volume = market_data.volume
        vol_ratio = current_volume / avg_volume if avg_volume else 1.0
        is_high_vol = vol_ratio > self.vol_threshold
        is_very_high_vol = vol_ratio > self.vol_threshold * 1.5

        bull_vol = sum(c.volume for c in candles[-20:] if c.close > c.open) or 1
        bear_vol = sum(c.volume for c in candles[-20:] if c.close < c.open) or 1
        total_vol = bull_vol + bear_vol
        buy_pressure = bull_vol / total_vol
        sell_pressure = bear_vol / total_vol

        price_up = market_data.change_percent > 0.3
        price_dn = market_data.change_percent < -0.3

        if is_high_vol and price_up and buy_pressure > 0.55:
            signal = Signal.BUY
            confidence = self.clamp(
                (vol_ratio - 1) * 0.25 + buy_pressure * 0.4 + (0.2 if is_very_high_vol else 0)
            )
            reasoning = (f"Volume {vol_ratio:.1f}x above average with {buy_pressure*100:.0f}% buy pressure. "
                         f"Strong institutional accumulation confirmed.")
        elif is_high_vol and price_dn and sell_pressure > 0.55:
            signal = Signal.SELL
            confidence = self.clamp(
                (vol_ratio - 1) * 0.25 + sell_pressure * 0.4 + (0.2 if is_very_high_vol else 0)
            )
            reasoning = (f"Volume {vol_ratio:.1f}x above average with {sell_pressure*100:.0f}% sell pressure. "
                         f"Institutional distribution in progress.")
        elif not is_high_vol:
            signal = Signal.NEUTRAL
            confidence = 0.25
            reasoning = f"Low volume ({vol_ratio:.1f}x avg). Moves may lack sustainability."
        else:
            signal = Signal.NEUTRAL
            confidence = 0.30
            reasoning = f"High volume but mixed direction. Buy pressure: {buy_pressure*100:.0f}%."

        score = confidence if signal == Signal.BUY else (-confidence if signal == Signal.SELL else 0.0)

        return AgentResult(
            agent=self.name, signal=signal,
            confidence=round(confidence, 3), score=round(score, 3),
            reasoning=reasoning,
            metadata={
                "volume": current_volume, "avg_volume": int(avg_volume),
                "volume_ratio": round(vol_ratio, 2),
                "buy_pressure": round(buy_pressure, 3),
                "sell_pressure": round(sell_pressure, 3),
                "is_high_volume": is_high_vol,
            },
        )
