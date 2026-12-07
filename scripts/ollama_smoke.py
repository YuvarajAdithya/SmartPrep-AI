"""Explicitly run after installing a model; measures a real local generation."""

import json
import time

from smartprep.config import Settings
from smartprep.integrations.ollama import OllamaProvider

settings = Settings.from_env()
start = time.monotonic()
text = OllamaProvider(settings.ollama_url, settings.ollama_model).generate(
    "Explain a Python variable in one short sentence."
)
print(
    json.dumps(
        {
            "status": "PASS",
            "seconds": round(time.monotonic() - start, 2),
            "characters": len(text),
            "model": settings.ollama_model,
        }
    )
)
