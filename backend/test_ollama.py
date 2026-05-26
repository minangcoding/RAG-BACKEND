import requests

OLLAMA_BASE_URL = "http://localhost:11434"

# Test chat
chat_response = requests.post(
    f"{OLLAMA_BASE_URL}/api/generate",
    json={
        "model": "qwen2.5:3b",
        "prompt": "Jelaskan apa itu RAG dalam bahasa Indonesia singkat.",
        "stream": False
    }
)

print("CHAT STATUS:", chat_response.status_code)
print(chat_response.json().get("response"))


# Test embedding
embedding_response = requests.post(
    f"{OLLAMA_BASE_URL}/api/embeddings",
    json={
        "model": "nomic-embed-text",
        "prompt": "Kios K adalah platform e-learning dan knowledge hub berbasis AI."
    }
)

print("EMBEDDING STATUS:", embedding_response.status_code)
embedding = embedding_response.json().get("embedding", [])
print("EMBEDDING LENGTH:", len(embedding))
print("FIRST 5 VALUES:", embedding[:5])