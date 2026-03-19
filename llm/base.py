from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """
    Pluggable LLM abstraction.
    Switch providers via config.yaml → llm.active
    """

    @abstractmethod
    def generate(self, prompt: str) -> str:
        """Generate a text response from the LLM."""
        ...

    def analyze_sentiment(self, news_items: list[str], symbol: str) -> dict:
        """
        Analyze sentiment of news items for a given symbol.
        Returns: {score: float, reasoning: str, bullish_count: int, bearish_count: int}
        """
        if not news_items:
            return {"score": 0.0, "reasoning": "No news available.", "bullish_count": 0, "bearish_count": 0}

        news_text = "\n".join(f"- {item}" for item in news_items[:5])
        prompt = f"""You are a financial analyst. Analyze the following news headlines for {symbol} and respond with:
1. A sentiment score from -1.0 (very bearish) to +1.0 (very bullish)
2. A one-line reasoning
3. Count of bullish and bearish signals

News:
{news_text}

Respond in this exact format:
SCORE: <float>
REASONING: <one line>
BULLISH: <int>
BEARISH: <int>"""

        response = self.generate(prompt)
        return self._parse_sentiment_response(response)

    def _parse_sentiment_response(self, response: str) -> dict:
        result = {"score": 0.0, "reasoning": "Neutral sentiment.", "bullish_count": 0, "bearish_count": 0}
        for line in response.strip().split("\n"):
            if line.startswith("SCORE:"):
                try:
                    result["score"] = max(-1.0, min(1.0, float(line.split(":")[1].strip())))
                except ValueError:
                    pass
            elif line.startswith("REASONING:"):
                result["reasoning"] = line.split(":", 1)[1].strip()
            elif line.startswith("BULLISH:"):
                try:
                    result["bullish_count"] = int(line.split(":")[1].strip())
                except ValueError:
                    pass
            elif line.startswith("BEARISH:"):
                try:
                    result["bearish_count"] = int(line.split(":")[1].strip())
                except ValueError:
                    pass
        return result
