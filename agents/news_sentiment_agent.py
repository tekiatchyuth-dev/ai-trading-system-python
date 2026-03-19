from .base_agent import BaseAgent, AgentResult, Signal
from brokers.base import MarketSnapshot
from llm import get_llm_provider
from config import CONFIG

MOCK_NEWS_DB: dict[str, list[str]] = {
    "RELIANCE": [
        "Reliance Jio reports record subscriber additions in Q3",
        "RIL green energy investments on track for 2025 targets",
    ],
    "TCS": [
        "TCS wins major digital transformation deal worth $500M",
        "TCS headcount grows for second consecutive quarter",
    ],
    "HDFCBANK": [
        "HDFC Bank NIM stabilizes; analysts upgrade target price",
        "HDFC Bank deposit growth concerns persist amid rate pressures",
    ],
    "INFY": [
        "Infosys raises FY25 revenue guidance on strong deal wins",
        "Infosys AI capabilities attract Fortune 500 clients",
    ],
    "NIFTY": [
        "FII inflows surge; markets poised for breakout above 24500",
        "Global cues positive; Nifty likely to test record highs",
    ],
    "BANKNIFTY": [
        "Banking sector to benefit from RBI rate cut expectations",
        "Credit growth remains robust across private sector banks",
    ],
}
DEFAULT_NEWS = [
    "Market sentiment cautiously positive ahead of F&O expiry",
    "Analysts recommend selective buying in current market conditions",
]


class NewsSentimentAgent(BaseAgent):
    """
    LLM-powered News Sentiment Agent.
    Fetches news for the symbol and runs sentiment analysis via the configured LLM.
    Switch LLM provider via config.yaml → llm.active (openai / ollama / mock).
    """
    name = "News Sentiment Agent"

    def __init__(self):
        cfg = CONFIG["agents"]["news_sentiment"]
        self.weight = cfg.get("weight", 0.20)
        self._llm = get_llm_provider()

    def analyze(self, market_data: MarketSnapshot) -> AgentResult:
        news = MOCK_NEWS_DB.get(market_data.symbol, DEFAULT_NEWS)
        result = self._llm.analyze_sentiment(news, market_data.symbol)

        score_val = result["score"]
        reasoning = result["reasoning"]
        bullish = result.get("bullish_count", 0)
        bearish = result.get("bearish_count", 0)

        if score_val > 0.3:
            signal = Signal.BUY
            confidence = self.clamp(score_val * 0.85)
        elif score_val < -0.2:
            signal = Signal.SELL
            confidence = self.clamp(abs(score_val) * 0.85)
        else:
            signal = Signal.NEUTRAL
            confidence = 0.35

        score = confidence if signal == Signal.BUY else (-confidence if signal == Signal.SELL else 0.0)

        return AgentResult(
            agent=self.name, signal=signal,
            confidence=round(confidence, 3), score=round(score, 3),
            reasoning=f"Sentiment: {reasoning} ({bullish} bullish, {bearish} bearish signals from {len(news)} articles.)",
            metadata={
                "news_count": len(news),
                "sentiment_score": score_val,
                "bullish_count": bullish,
                "bearish_count": bearish,
                "top_headline": news[0] if news else "N/A",
                "llm_provider": type(self._llm).__name__,
            },
        )
