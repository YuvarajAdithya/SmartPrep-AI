import json
from uuid import uuid4

import httpx
import pytest

from smartprep.config import local_service_url
from smartprep.integrations.judge import DisabledJudge, JudgeRequest, JudgeUnavailable
from smartprep.integrations.ollama import OllamaProvider, ProviderUnavailable
from smartprep.tasks import celery, ping


@pytest.mark.parametrize(
    "url",
    [
        "https://cloud.example",
        "http://evil.example",
        "http://localhost@evil.example",
        "http://localhost/api",
        "http://localhost?redirect=evil",
        "http://localhost#evil",
        "file:///tmp/model",
        "http://user:pass@localhost",
        "http://169.254.169.254",
        "http://localhost:invalid",
        "http://localhost:0",
        "http://localhost:99999",
    ],
)
def test_provider_endpoint_cannot_escape_local_allowlist(url):
    with pytest.raises(ValueError):
        local_service_url(url, "ollama")


def test_ollama_real_adapter_contract_with_fake_transport():
    def respond(request):
        payload = json.loads(request.content)
        assert request.url == "http://ollama:11434/api/generate"
        assert payload["stream"] is False
        assert payload["options"]["num_predict"] == 1024
        return httpx.Response(200, json={"response": "A variable names a value.", "done": True})

    provider = OllamaProvider("http://ollama:11434", "test-model", httpx.MockTransport(respond))
    assert provider.generate("Explain variables") == "A variable names a value."


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(503),
        httpx.Response(302, headers={"Location": "https://cloud.example"}),
        httpx.Response(200, text="not-json"),
        httpx.Response(200, json={"response": "ok"}),
        httpx.Response(200, json={"done": True, "response": 123}),
        httpx.Response(200, json=[]),
        httpx.Response(200, text="x" * 256001),
    ],
)
def test_provider_failures_are_explicit(response):
    provider = OllamaProvider(
        "http://localhost:11434", "model", httpx.MockTransport(lambda _: response)
    )
    with pytest.raises(ProviderUnavailable):
        provider.generate("Explain loops")


def test_provider_timeout_has_no_cloud_fallback():
    def timeout(request):
        raise httpx.ReadTimeout("timed out", request=request)

    provider = OllamaProvider("http://localhost:11434", "model", httpx.MockTransport(timeout))
    with pytest.raises(ProviderUnavailable):
        provider.generate("Explain loops")


def test_provider_requires_model_and_bounded_prompt():
    with pytest.raises(ProviderUnavailable):
        OllamaProvider("http://localhost:11434", "").generate("hi")
    with pytest.raises(ValueError):
        OllamaProvider("http://localhost:11434", "model").generate("x" * 16001)


@pytest.mark.parametrize("language", ["python", "cpp", "java"])
def test_judge_is_disabled_even_for_valid_requests(language):
    request = JudgeRequest(str(uuid4()), str(uuid4()), language, "trusted example")
    with pytest.raises(JudgeUnavailable):
        DisabledJudge().submit(request)


@pytest.mark.parametrize("language,source", [("sh", "ls"), ("python", ""), ("java", "a" * 48001)])
def test_invalid_judge_request_is_rejected(language, source):
    with pytest.raises(ValueError):
        JudgeRequest(str(uuid4()), str(uuid4()), language, source)


def test_worker_uses_json_and_only_maintenance_task():
    assert celery.conf.accept_content == ["json"]
    assert celery.conf.task_default_queue == "maintenance"
    assert ping.run() == {
        "status": "ok",
        "stage": 1,
    }  # local function, NOT a queue integration test
