from abc import ABC, abstractmethod
from typing import List, Dict, Any


class BaseAIProvider(ABC):
    """
    Base class untuk semua AI provider.

    Semua provider seperti Ollama, OpenAI, Gemini, atau Mock
    wajib mengikuti kontrak method ini.
    """

    @abstractmethod
    def generate_chat(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.2
    ) -> str:
        """
        Generate jawaban chat dari model AI.
        """
        pass

    @abstractmethod
    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding vector dari text.
        """
        pass

    @abstractmethod
    def health_check(self) -> Dict[str, Any]:
        """
        Cek apakah provider aktif dan bisa dipakai.
        """
        pass