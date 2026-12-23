"""Opt-in local model integration check. Requires a running Ollama model."""

import os

import pytest
from test_workspace import ORIGIN, register

from smartprep.integrations.ollama import OllamaProvider

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_MENTOR_LIVE") != "1", reason="Requires a running local Ollama model"
)


def test_local_model_through_mentor_endpoint(app, client):
    csrf = register(client, "live-mentor@example.test")
    app.extensions["mentor_provider"] = OllamaProvider(
        os.getenv("OLLAMA_URL", "http://127.0.0.1:11434"),
        os.getenv("OLLAMA_MODEL", "qwen2.5-coder:0.5b"),
    )
    app.extensions["redis"].lock.return_value.acquire.return_value = True
    response = client.post(
        "/api/v1/mentor",
        headers={**ORIGIN, "X-CSRF-Token": csrf},
        json={
            "exercise": "warming-steps",
            "language": "python",
            "mode": "explain",
            "source": "def count(a):\n    return len(a)\n",
        },
    )
    assert response.status_code == 200
    assert isinstance(response.json["answer"], str) and response.json["answer"].strip()
