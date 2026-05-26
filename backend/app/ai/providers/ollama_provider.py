from typing import List, Dict, Any
import requests

from app.config import settings
from app.ai.providers.base import BaseAIProvider


class OllamaProvider(BaseAIProvider):
    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL.rstrip("/")
        self.chat_model = settings.OLLAMA_CHAT_MODEL
        self.embedding_model = settings.OLLAMA_EMBEDDING_MODEL

    def generate_chat(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.2
    ) -> str:
        """
        Generate response dari Ollama chat model.
        """

        final_prompt = prompt

        if system_prompt:
            final_prompt = f"""
{system_prompt}

User request:
{prompt}
""".strip()

        payload = {
            "model": self.chat_model,
            "prompt": final_prompt,
            "stream": False,
            "options": {
                "temperature": temperature
            }
        }

        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=120
            )

            response.raise_for_status()
            data = response.json()

            return data.get("response", "").strip()

        except requests.exceptions.ConnectionError:
            raise RuntimeError(
                "Tidak bisa terhubung ke Ollama. Pastikan Ollama berjalan di http://localhost:11434"
            )
        except requests.exceptions.Timeout:
            raise RuntimeError(
                "Request ke Ollama timeout. Model mungkin terlalu berat atau komputer sedang lambat."
            )
        except requests.exceptions.RequestException as error:
            raise RuntimeError(f"Ollama request error: {str(error)}")

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding dari Ollama embedding model.

        Ollama versi baru menggunakan /api/embed dengan field input.
        Endpoint lama /api/embeddings masih dicoba sebagai fallback.
        """

        # Endpoint baru Ollama
        new_payload = {
            "model": self.embedding_model,
            "input": text
        }

        try:
            response = requests.post(
                f"{self.base_url}/api/embed",
                json=new_payload,
                timeout=120
            )

            response.raise_for_status()
            data = response.json()

            embeddings = data.get("embeddings")

            if embeddings and isinstance(embeddings, list):
                first_embedding = embeddings[0]
                if first_embedding:
                    return first_embedding

        except Exception:
            # Fallback ke endpoint lama
            pass

        # Endpoint lama Ollama
        old_payload = {
            "model": self.embedding_model,
            "prompt": text
        }

        try:
            response = requests.post(
                f"{self.base_url}/api/embeddings",
                json=old_payload,
                timeout=120
            )

            response.raise_for_status()
            data = response.json()

            embedding = data.get("embedding")

            if not embedding:
                raise RuntimeError("Ollama tidak mengembalikan embedding.")

            return embedding

        except requests.exceptions.ConnectionError:
            raise RuntimeError(
                "Tidak bisa terhubung ke Ollama. Pastikan Ollama berjalan di http://localhost:11434"
            )
        except requests.exceptions.Timeout:
            raise RuntimeError(
                "Request embedding ke Ollama timeout."
            )
        except requests.exceptions.RequestException as error:
            raise RuntimeError(f"Ollama embedding error: {str(error)}")

    def health_check(self) -> Dict[str, Any]:
        """
        Cek status Ollama dan model yang tersedia.
        """

        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=10
            )

            response.raise_for_status()
            data = response.json()

            models = data.get("models", [])
            model_names = [model.get("name") for model in models]

            return {
                "provider": "ollama",
                "status": "healthy",
                "base_url": self.base_url,
                "chat_model": self.chat_model,
                "embedding_model": self.embedding_model,
                "available_models": model_names
            }

        except requests.exceptions.ConnectionError:
            return {
                "provider": "ollama",
                "status": "unhealthy",
                "message": "Ollama tidak berjalan. Jalankan Ollama terlebih dahulu."
            }
        except Exception as error:
            return {
                "provider": "ollama",
                "status": "unhealthy",
                "message": str(error)
            }