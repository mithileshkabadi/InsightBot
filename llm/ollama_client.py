import requests


class OllamaError(RuntimeError):
    pass


class OllamaClient:
    def __init__(self, host, model, timeout_seconds=120):
        self.host = host.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds

    def generate(self, prompt: str) -> str:
        try:
            response = requests.post(
                f"{self.host}/api/generate",
                json={"model": self.model, "prompt": prompt, "stream": False},
                timeout=self.timeout_seconds,
            )
        except requests.RequestException as exc:
            raise OllamaError("Ollama unavailable.") from exc

        if response.status_code == 404:
            raise OllamaError(f"Ollama model is missing: {self.model}.")
        if response.status_code >= 400:
            raise OllamaError(f"Ollama request failed with status {response.status_code}.")

        try:
            payload = response.json()
        except ValueError as exc:
            raise OllamaError("Ollama returned an invalid JSON response.") from exc

        generated_text = payload.get("response")
        if not isinstance(generated_text, str):
            raise OllamaError("Ollama response did not include generated text.")
        return generated_text.strip()

    def health_check(self) -> bool:
        try:
            response = requests.get(f"{self.host}/api/tags", timeout=5)
        except requests.RequestException:
            return False
        return response.status_code == 200
