"""
Mock LLM — deterministic sentiment scores based on symbol seed.
No API key needed. Useful for development and testing.
"""
import math
import random
from .base import LLMProvider
from config import CONFIG


MOCK_SENTIMENT_DB = {
    "RELIANCE":   {"score": 0.72, "reasoning": "Strong JIO growth and green energy push", "bullish_count": 2, "bearish_count": 0},
    "TCS":        {"score": 0.80, "reasoning": "Record deal wins and AI integration", "bullish_count": 2, "bearish_count": 0},
    "HDFCBANK":   {"score": 0.40, "reasoning": "NIM stabilizing but deposit growth slow", "bullish_count": 1, "bearish_count": 1},
    "INFY":       {"score": 0.85, "reasoning": "Raised guidance and strong deal pipeline", "bullish_count": 2, "bearish_count": 0},
    "ICICIBANK":  {"score": 0.65, "reasoning": "Asset quality improving, growth robust", "bullish_count": 2, "bearish_count": 0},
    "SBIN":       {"score": 0.55, "reasoning": "Credit growth strong, PSB concerns minor", "bullish_count": 1, "bearish_count": 0},
    "NIFTY":      {"score": 0.60, "reasoning": "FII inflows positive, global cues supportive", "bullish_count": 2, "bearish_count": 0},
    "BANKNIFTY":  {"score": 0.65, "reasoning": "Rate cut expectations boost banking sector", "bullish_count": 2, "bearish_count": 0},
}

class MockLLMProvider(LLMProvider):
    """
    Mock LLM that returns pre-seeded sentiment data.
    Used when llm.active = 'mock' in config.yaml.
    """

    def generate(self, prompt: str) -> str:
        variance = CONFIG["llm"]["mock"].get("sentiment_variance", 0.3)
        score = round(random.uniform(-variance, variance), 2)
        return f"SCORE: {score}\nREASONING: Mixed market signals detected.\nBULLISH: 1\nBEARISH: 1"

    def analyze_sentiment(self, news_items: list, symbol: str) -> dict:
        if symbol in MOCK_SENTIMENT_DB:
            return MOCK_SENTIMENT_DB[symbol]
        seed = sum(ord(c) for c in symbol)
        score = round((math.sin(seed) * 0.5), 2)
        return {
            "score": score,
            "reasoning": "Neutral to mildly positive market sentiment based on sector trends.",
            "bullish_count": 1,
            "bearish_count": 0 if score > 0 else 1,
        }
