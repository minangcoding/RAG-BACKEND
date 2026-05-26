from app.config import settings
from app.ai.providers.base import BaseAIProvider
from app.ai.providers.ollama_provider import OllamaProvider
from app.ai.providers.mock_provider import MockProvider


def get_ai_provider() -> BaseAIProvider:
    provider = settings.AI_PROVIDER.lower().strip()

    if provider == "ollama":
        return OllamaProvider()

    if provider == "mock":
        return MockProvider()

    raise ValueError(
        f"AI provider '{settings.AI_PROVIDER}' belum didukung. "
        "Gunakan AI_PROVIDER=ollama atau AI_PROVIDER=mock."
    )