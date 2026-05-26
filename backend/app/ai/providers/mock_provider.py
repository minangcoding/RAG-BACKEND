from typing import List, Dict, Any

from app.ai.providers.base import BaseAIProvider


class MockProvider(BaseAIProvider):
    def generate_chat(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.2
    ) -> str:
        return (
            "Ini adalah jawaban dari Mock AI Provider. "
            "Provider ini dipakai untuk testing tanpa menjalankan model AI lokal. "
            f"Pertanyaan kamu: {prompt}"
        )

    def generate_embedding(self, text: str) -> List[float]:
        """
        Return dummy embedding 768 dimensi supaya cocok dengan schema vector(768).
        """
        return [0.01] * 768

    def health_check(self) -> Dict[str, Any]:
        return {
            "provider": "mock",
            "status": "healthy",
            "message": "Mock provider aktif untuk testing.",
            "embedding_dimension": 768
        }