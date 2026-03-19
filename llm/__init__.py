from .base import LLMProvider
from .mock_llm import MockLLMProvider
from .openai_llm import OpenAIProvider
from .ollama_llm import OllamaProvider
from config import CONFIG


def get_llm_provider() -> LLMProvider:
    active = CONFIG["llm"]["active"]
    if active == "openai":
        return OpenAIProvider()
    elif active == "ollama":
        return OllamaProvider()
    else:
        return MockLLMProvider()


__all__ = ["LLMProvider", "MockLLMProvider", "OpenAIProvider", "OllamaProvider", "get_llm_provider"]
