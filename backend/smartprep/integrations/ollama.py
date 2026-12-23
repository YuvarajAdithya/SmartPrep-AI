from typing import Protocol

import httpx

from smartprep.config import local_service_url


class ProviderUnavailable(RuntimeError):
    pass


class MentorProvider(Protocol):
    def generate(self, prompt: str) -> str: ...
    def generate_json(self, prompt: str, schema: dict) -> str: ...


class OllamaProvider:
    """Explicit local endpoint, bounded request/response, no cloud fallback or tools."""

    def __init__(self, base_url: str, model: str, transport=None):
        self.base_url = local_service_url(base_url, "ollama")
        self.model = model
        self.transport = transport

    def generate(self, prompt: str) -> str:
        return self._generate(prompt)

    def generate_json(self, prompt: str, schema: dict) -> str:
        return self._generate(prompt, schema)

    def _generate(self, prompt: str, schema=None) -> str:
        if not self.model:
            raise ProviderUnavailable("Select and install a local model first")
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 16000:
            raise ValueError("Prompt must contain 1 to 16000 characters")
        try:
            with httpx.Client(
                base_url=self.base_url,
                timeout=httpx.Timeout(60, connect=2),
                follow_redirects=False,
                trust_env=False,
                transport=self.transport,
            ) as client:
                with client.stream(
                    "POST",
                    "/api/generate",
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {"num_predict": 1024, "num_ctx": 4096},
                    }
                    | ({"format": schema} if schema is not None else {}),
                ) as response:
                    response.raise_for_status()
                    body = bytearray()
                    for chunk in response.iter_bytes():
                        body.extend(chunk)
                        if len(body) > 256000:
                            raise ProviderUnavailable("Local AI response exceeded limit")
                    import json

                    data = json.loads(body)
            result = data.get("response")
            if data.get("done") is not True or not isinstance(result, str) or not result.strip():
                raise ProviderUnavailable("Local AI returned an invalid response")
            return result
        except (httpx.HTTPError, ValueError, TypeError, AttributeError) as error:
            raise ProviderUnavailable("Local AI unavailable or returned invalid data") from error
