"""Opt-in end-to-end practice generation with a running local model."""

import os

import pytest
from test_workspace import ORIGIN, register

from smartprep.integrations.ollama import OllamaProvider

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_PRACTICE_LIVE") != "1", reason="Requires a running local Ollama model"
)


def test_local_model_creates_validated_practice(app, client):
    csrf = register(client, "live-practice@example.test")
    app.extensions["mentor_provider"] = OllamaProvider(
        os.getenv("OLLAMA_URL", "http://127.0.0.1:11434"),
        os.getenv("OLLAMA_MODEL", "qwen2.5-coder:0.5b"),
    )
    app.extensions["redis"].lock.return_value.acquire.return_value = True
    for focus in ("control", "sequences"):
        response = client.post(
            "/api/v1/practice",
            headers={**ORIGIN, "X-CSRF-Token": csrf},
            json={"focus": focus},
        )
        assert response.status_code == 201
        assert response.json["exercise"]["origin"] == "ai"
