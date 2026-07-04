import requests

from core.config import Settings, get_settings


class EmbeddingError(Exception):
    pass


def get_embedding(text: str, settings: Settings | None = None) -> list[float]:
    active_settings = settings or get_settings()
    try:
        response = requests.post(
            f"{active_settings.ollama_host.rstrip('/')}/api/embeddings",
            json={"model": active_settings.ollama_embed_model, "prompt": text},
            timeout=60,
        )
    except requests.RequestException as exc:
        raise EmbeddingError(f"Ollama embedding request failed: {exc}") from exc

    if response.status_code == 404:
        raise EmbeddingError(
            f"Ollama embedding model '{active_settings.ollama_embed_model}' was not found."
        )
    if response.status_code >= 400:
        raise EmbeddingError(
            f"Ollama embedding request failed with status {response.status_code}."
        )

    try:
        payload = response.json()
    except ValueError as exc:
        raise EmbeddingError("Ollama embedding response was not valid JSON.") from exc

    embedding = payload.get("embedding")
    if not isinstance(embedding, list):
        raise EmbeddingError("Ollama embedding response did not include an embedding.")
    return embedding
