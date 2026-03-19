from .base_agent import BaseAgent, AgentResult, Signal
from brokers.base import MarketSnapshot, Candle
from config import CONFIG


def _detect_order_blocks(candles: list[Candle]) -> list[dict]:
    blocks = []
    for i in range(2, len(candles) - 1):
        prev, curr, nxt = candles[i - 1], candles[i], candles[i + 1]
        prev_bull = prev.close > prev.open
        curr_bear = curr.close < curr.open
        next_bull = nxt.close > nxt.open
        if prev_bull and curr_bear and next_bull and curr.volume > prev.volume * 1.2:
            blocks.append({"type": "bullish_ob", "price": curr.low,
                           "strength": min((curr.volume / prev.volume - 1) * 2, 1)})
        prev_bear = prev.close < prev.open
        curr_bull = curr.close > curr.open
        next_bear = nxt.close < nxt.open
        if prev_bear and curr_bull and next_bear and curr.volume > prev.volume * 1.2:
            blocks.append({"type": "bearish_ob", "price": curr.high,
                           "strength": min((curr.volume / prev.volume - 1) * 2, 1)})
    return blocks


def _detect_fvgs(candles: list[Candle]) -> list[dict]:
    fvgs = []
    for i in range(1, len(candles) - 1):
        before, after = candles[i - 1], candles[i + 1]
        if after.low > before.high:
            fvgs.append({"type": "bullish_fvg", "mid": (after.low + before.high) / 2,
                         "size": after.low - before.high})
        if after.high < before.low:
            fvgs.append({"type": "bearish_fvg", "mid": (after.high + before.low) / 2,
                         "size": before.low - after.high})
    return fvgs


class SmartMoneyAgent(BaseAgent):
    """
    Smart Money Concept (SMC) Agent.
    Detects Order Blocks, Fair Value Gaps, and market structure shifts.
    """
    name = "Smart Money Concept Agent"

    def __init__(self):
        cfg = CONFIG["agents"]["smart_money"]
        self.weight = cfg.get("weight", 0.25)
        self.lookback = cfg.get("lookback_candles", 20)

    def analyze(self, market_data: MarketSnapshot) -> AgentResult:
        candles = market_data.candles
        if len(candles) < 10:
            return AgentResult(agent=self.name, signal=Signal.NEUTRAL, confidence=0.2,
                               score=0.0, reasoning="Insufficient data for SMC analysis.")

        order_blocks = _detect_order_blocks(candles)
        fvgs = _detect_fvgs(candles)

        recent = candles[-10:]
        prev = candles[-20:-10]

        recent_high = max(c.high for c in recent)
        recent_low = min(c.low for c in recent)
        prev_high = max(c.high for c in prev)
        prev_low = min(c.low for c in prev)

        hh = recent_high > prev_high   # Higher Highs
        hl = recent_low > prev_low     # Higher Lows
        ll = recent_low < prev_low     # Lower Lows
        lh = recent_high < prev_high   # Lower Highs

        bull_score = (0.3 if hh else 0) + (0.4 if hl else 0)
        bear_score = (0.4 if ll else 0) + (0.3 if lh else 0)

        bullish_obs = [ob for ob in order_blocks if ob["type"] == "bullish_ob"]
        if bullish_obs:
            bull_score += 0.3
        bearish_obs = [ob for ob in order_blocks if ob["type"] == "bearish_ob"]
        if bearish_obs:
            bear_score += 0.3

        net = bull_score - bear_score
        confidence = self.clamp(abs(net) + 0.2)

        if net > 0.3:
            signal = Signal.BUY
            structure = f"{'HH ' if hh else ''}{'HL' if hl else ''}".strip()
            reasoning = (f"SMC bullish structure: {structure}. {len(order_blocks)} order blocks, "
                         f"{len(fvgs)} FVGs detected. Institutional accumulation visible.")
        elif net < -0.3:
            signal = Signal.SELL
            structure = f"{'LL ' if ll else ''}{'LH' if lh else ''}".strip()
            reasoning = (f"SMC bearish structure: {structure}. Distribution phase in progress. "
                         f"Smart money exiting. {len(bearish_obs)} bearish OBs.")
        else:
            signal = Signal.NEUTRAL
            reasoning = (f"SMC: Market in consolidation. {len(order_blocks)} OBs, "
                         f"{len(fvgs)} FVGs. Wait for breakout confirmation.")

        score = confidence if signal == Signal.BUY else (-confidence if signal == Signal.SELL else 0.0)

        return AgentResult(
            agent=self.name, signal=signal,
            confidence=round(confidence, 3), score=round(score, 3),
            reasoning=reasoning,
            metadata={
                "order_blocks": len(order_blocks), "fvgs": len(fvgs),
                "higher_highs": hh, "higher_lows": hl,
                "lower_lows": ll, "lower_highs": lh,
            },
        )
