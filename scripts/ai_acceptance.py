"""Real local-only AI smoke/latency check, run in the API container via stdin."""

import json
import time

import httpx

from smartprep.config import Settings
from smartprep.integrations.ollama import OllamaProvider

settings = Settings.from_env()
provider = OllamaProvider(settings.ollama_url, settings.ollama_model)
with httpx.Client(base_url=settings.ollama_url, timeout=30, trust_env=False) as client:
    version = client.get("/api/version")
    version.raise_for_status()
    ollama_version = version.json()["version"]
    tags = client.get("/api/tags").json()
    assert any(item["name"] == settings.ollama_model for item in tags["models"])
    # Unload to measure a cold request; this does not remove the downloaded model.
    client.post(
        "/api/generate", json={"model": settings.ollama_model, "keep_alive": 0}
    ).raise_for_status()
    records = []
    prompts = [
        "Explain what a Python variable is in one short sentence.",
        "What is 6 multiplied by 7? Reply with only the number.",
    ]
    for phase, prompt in zip(("cold", "warm"), prompts, strict=True):
        start = time.monotonic()
        result = provider.generate(prompt)
        assert result.strip()
        if phase == "warm":
            assert "42" in result
        records.append(
            {
                "phase": phase,
                "seconds": round(time.monotonic() - start, 3),
                "response": result,
                "model": settings.ollama_model,
            }
        )
    running = client.get("/api/ps").json()
    for item in running.get("models", []):
        records.append(
            {
                "loaded_model": item.get("name"),
                "memory_bytes": item.get("size"),
                "gpu_memory_bytes": item.get("size_vram"),
                "context_length": item.get("context_length"),
            }
        )
    # Release model memory after this acceptance test on the shared laptop.
    client.post(
        "/api/generate", json={"model": settings.ollama_model, "keep_alive": 0}
    ).raise_for_status()
print(json.dumps({"status": "PASS", "ollama_version": ollama_version, "checks": records}, indent=2))
