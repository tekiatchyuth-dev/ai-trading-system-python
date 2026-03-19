"""
OpenAI LLM provider.
Requires: pip install openai
Set api_key in config/config.yaml → llm.openai.api_key
"""
from .base import LLMProvider
from config import CONFIG
from utils.logger import get_logger

logger = get_logger(__name__)


class OpenAIProvider(LLMProvider):

    def __init__(self):
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError("Install openai: pip install openai")
        cfg = CONFIG["llm"]["openai"]
        self.client = OpenAI(api_key=cfg["api_key"])
        self.model = cfg.get("model", "gpt-4o-mini")
        self.temperature = cfg.get("temperature", 0.2)
        logger.info(f"OpenAI provider initialized with model={self.model}")

    def generate(self, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=self.temperature,
            max_tokens=256,
        )
        return response.choices[0].message.content.strip()
