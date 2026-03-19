"""
Risk Management Module.
Calculates stop-loss, target, position size, and risk-reward ratio.
"""
from config import CONFIG
from utils.indicators import calculate_atr


class RiskManager:

    def __init__(self):
        cfg = CONFIG["risk"]
        self.min_confidence = cfg.get("min_confidence", 0.45)
        self.atr_sl_mult = cfg.get("atr_sl_multiplier", 1.5)
        self.atr_tgt_mult = cfg.get("atr_target_multiplier", 2.5)
        self.max_risk_pct = cfg.get("max_risk_per_trade", 0.02)

    def calculate_levels(
        self,
        signal: str,
        ltp: float,
        highs: list[float],
        lows: list[float],
        closes: list[float],
    ) -> dict:
        atr = calculate_atr(highs, lows, closes) or ltp * 0.01

        if signal == "CALL":
            stop_loss = round(ltp - atr * self.atr_sl_mult, 2)
            target = round(ltp + atr * self.atr_tgt_mult, 2)
        elif signal == "PUT":
            stop_loss = round(ltp + atr * self.atr_sl_mult, 2)
            target = round(ltp - atr * self.atr_tgt_mult, 2)
        else:
            stop_loss = round(ltp * 0.985, 2)
            target = round(ltp * 1.025, 2)

        sl_dist = abs(ltp - stop_loss)
        tgt_dist = abs(target - ltp)
        risk_reward = round(tgt_dist / sl_dist, 2) if sl_dist else 0

        return {
            "stop_loss": stop_loss,
            "target": target,
            "risk_reward": risk_reward,
            "atr": round(atr, 2),
            "sl_distance": round(sl_dist, 2),
            "target_distance": round(tgt_dist, 2),
        }

    def calculate_position_size(self, capital: float, ltp: float, stop_loss: float) -> int:
        sl_dist = abs(ltp - stop_loss)
        if sl_dist == 0:
            return 0
        risk_amount = capital * self.max_risk_pct
        qty = int(risk_amount / sl_dist)
        return max(1, qty)
