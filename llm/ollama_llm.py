"""
Ollama local LLM provider.
Run Ollama locally: https://ollama.ai
Set base_url and model in config/config.yaml → llm.ollama
"""
from .base import LLMProvider
from config import CONFIG
from utils.logger import get_logger

logger = get_logger(__name__)


class OllamaProvider(LLMProvider):

    def __init__(self):
        try:
            import requests
            self.requests = requests
        except ImportError:
            raise ImportError("Install requests: pip install requests")
        cfg = CONFIG["llm"]["ollama"]
        self.base_url = cfg.get("base_url", "http://localhost:11434")
        self.model = cfg.get("model", "llama3.2")
        logger.info(f"Ollama provider initialized: {self.base_url} model={self.model}")

    def generate(self, prompt: str) -> str:
        resp = self.requests.post(
            f"{self.base_url}/api/generate",
            json={"model": self.model, "prompt": prompt, "stream": False},
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()
