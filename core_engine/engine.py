"""
Core Analysis Engine — Heart of the system.
Runs all agents for a single symbol and aggregates into a final signal.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from agents import RSIAgent, MovingAverageAgent, SmartMoneyAgent, VolumeAgent, NewsSentimentAgent
from agents.base_agent import AgentResult, BaseAgent
from brokers.base import BrokerInterface
from risk import RiskManager
from utils.indicators import calculate_rsi, calculate_sma, calculate_ema
from utils.logger import get_logger
from config import CONFIG

logger = get_logger(__name__)


@dataclass
class AnalysisReport:
    symbol: str
    timeframe: str
    final_signal: str          # CALL / PUT / NO_TRADE
    confidence: float
    stop_loss: float
    target: float
    risk_reward: float
    market_data: dict
    agent_outputs: list[AgentResult]
    reasoning: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "finalSignal": self.final_signal,
            "confidence": round(self.confidence, 4),
            "stopLoss": self.stop_loss,
            "target": self.target,
            "riskReward": self.risk_reward,
            "marketData": self.market_data,
            "agentOutputs": [a.to_dict() for a in self.agent_outputs],
            "reasoning": self.reasoning,
            "timestamp": self.timestamp,
        }


def _build_active_agents(cfg: dict) -> list[tuple[BaseAgent, float]]:
    """Build list of (agent, weight) for enabled agents."""
    agents_cfg = cfg.get("agents", {})
    agents: list[tuple[BaseAgent, float]] = []

    if agents_cfg.get("rsi", {}).get("enabled", True):
        a = RSIAgent()
        agents.append((a, a.weight))
    if agents_cfg.get("moving_average", {}).get("enabled", True):
        a = MovingAverageAgent()
        agents.append((a, a.weight))
    if agents_cfg.get("smart_money", {}).get("enabled", True):
        a = SmartMoneyAgent()
        agents.append((a, a.weight))
    if agents_cfg.get("volume", {}).get("enabled", True):
        a = VolumeAgent()
        agents.append((a, a.weight))
    if agents_cfg.get("news_sentiment", {}).get("enabled", True):
        a = NewsSentimentAgent()
        agents.append((a, a.weight))

    return agents


class CoreAnalysisEngine:
    """
    Runs the full multi-agent pipeline for a single symbol.
    
    Flow:
        symbol → broker.get_data() → run agents → aggregate → risk → AnalysisReport
    """

    def __init__(self, broker: BrokerInterface):
        self.broker = broker
        self.risk = RiskManager()
        self.min_confidence = CONFIG["risk"].get("min_confidence", 0.45)
        self._agents = _build_active_agents(CONFIG)

    def analyze(self, symbol: str, timeframe: str = "15m") -> AnalysisReport:
        """Run the complete analysis pipeline for a single symbol."""
        logger.info(f"Analyzing {symbol} [{timeframe}]")

        market_data = self.broker.get_data(symbol, timeframe)
        candles = market_data.candles
        closes = [c.close for c in candles]
        highs = [c.high for c in candles]
        lows = [c.low for c in candles]

        rsi = calculate_rsi(closes)
        sma20 = calculate_sma(closes, 20)
        sma50 = calculate_sma(closes, 50)
        ema9 = calculate_ema(closes, 9)

        market_dict = {
            "symbol": market_data.symbol,
            "ltp": market_data.ltp,
            "open": market_data.open,
            "high": market_data.high,
            "low": market_data.low,
            "close": market_data.close,
            "volume": market_data.volume,
            "change": market_data.change,
            "changePercent": market_data.change_percent,
            "rsi": rsi,
            "sma20": sma20,
            "sma50": sma50,
            "ema9": ema9,
        }

        # Run all enabled agents
        results: list[AgentResult] = []
        for agent, _ in self._agents:
            try:
                result = agent.analyze(market_data)
                results.append(result)
            except Exception as e:
                logger.warning(f"Agent {agent.name} failed for {symbol}: {e}")

        # Weighted score aggregation
        total_weight = sum(w for _, w in self._agents[:len(results)])
        weighted_score = sum(
            (self._agents[i][1] / total_weight) * results[i].score
            for i in range(len(results))
        )
        avg_confidence = sum(r.confidence for r in results) / len(results) if results else 0

        final_confidence = min(abs(weighted_score) * 0.6 + avg_confidence * 0.4, 0.98)

        if final_confidence >= self.min_confidence:
            if weighted_score > 0.05:
                final_signal = "CALL"
            elif weighted_score < -0.05:
                final_signal = "PUT"
            else:
                final_signal = "NO_TRADE"
        else:
            final_signal = "NO_TRADE"

        levels = self.risk.calculate_levels(
            final_signal, market_data.ltp, highs, lows, closes
        )

        bull_agents = [r.agent for r in results if r.signal.value == "BUY"]
        bear_agents = [r.agent for r in results if r.signal.value == "SELL"]
        neutral_agents = [r.agent for r in results if r.signal.value == "NEUTRAL"]

        if final_signal == "CALL":
            reasoning = (
                f"CALL signal with {final_confidence*100:.1f}% confidence. "
                f"Bullish consensus: {', '.join(bull_agents)}. "
                + (f"Opposing: {', '.join(bear_agents)}. " if bear_agents else "")
                + f"SL: {levels['stop_loss']}, Target: {levels['target']}, R:R=1:{levels['risk_reward']}."
            )
        elif final_signal == "PUT":
            reasoning = (
                f"PUT signal with {final_confidence*100:.1f}% confidence. "
                f"Bearish consensus: {', '.join(bear_agents)}. "
                + (f"Opposing: {', '.join(bull_agents)}. " if bull_agents else "")
                + f"SL: {levels['stop_loss']}, Target: {levels['target']}, R:R=1:{levels['risk_reward']}."
            )
        else:
            reasoning = (
                f"NO TRADE — confidence {final_confidence*100:.1f}% below threshold "
                f"({self.min_confidence*100:.0f}%). "
                f"Mixed signals: {len(bull_agents)} bull, {len(bear_agents)} bear, "
                f"{len(neutral_agents)} neutral agents."
            )

        logger.info(f"{symbol}: {final_signal} ({final_confidence*100:.1f}%)")

        return AnalysisReport(
            symbol=symbol.upper(),
            timeframe=timeframe,
            final_signal=final_signal,
            confidence=round(final_confidence, 4),
            stop_loss=levels["stop_loss"],
            target=levels["target"],
            risk_reward=levels["risk_reward"],
            market_data=market_dict,
            agent_outputs=results,
            reasoning=reasoning,
        )
