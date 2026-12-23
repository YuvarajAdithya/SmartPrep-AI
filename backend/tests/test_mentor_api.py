from unittest.mock import Mock

from redis.exceptions import ConnectionError, LockNotOwnedError
from test_workspace import ORIGIN, register

from smartprep.integrations.ollama import ProviderUnavailable


def test_mentor_actions_and_static_inspection(app, client):
    csrf = register(client, "mentor@example.test")
    headers = {**ORIGIN, "X-CSRF-Token": csrf}
    payload = {
        "exercise": "warming-steps",
        "language": "python",
        "mode": "explain",
        "source": "def count(a):\n    if a:\n        return 1\n    return 0\n",
    }
    provider = app.extensions["mentor_provider"] = Mock()
    provider.generate.return_value = "The function checks whether the list is empty."
    lock = app.extensions["redis"].lock.return_value
    lock.acquire.return_value = True

    def ask(**changes):
        return client.post("/api/v1/mentor", headers=headers, json={**payload, **changes})

    assert client.post("/api/v1/mentor", json=payload).status_code == 403
    assert ask().json == {"answer": provider.generate.return_value}
    assert "student_code" in provider.generate.call_args.args[0]
    lock.release.assert_called_once()
    assert ask(mode="hint", hint_level=2).status_code == 200
    assert ask(mode="hint", hint_level=4).status_code == 400
    assert ask(exercise="missing").status_code == 400
    assert ask(source="\ud800").status_code == 400
    before = provider.generate.call_count
    analysis = ask(mode="inspect").json["analysis"]
    assert analysis["functions"] == 1 and analysis["branches"] == 1
    assert provider.generate.call_count == before
    simple = "def count(a):\n    return sum(x < y for x, y in zip(a, a[1:]))\n"
    assert "O(n) time" in ask(mode="complexity", source=simple).json["answer"]
    assert provider.generate.call_count == before
    trace = ask(mode="trace").json["trace"]
    assert trace["output"] == 2 and len(trace["steps"]) == 4
    assert ask(mode="trace", exercise="first-repeat").json["trace"]["output"] == 3
    assert provider.generate.call_count == before
    assert "Could not parse" in ask(mode="inspect", source="def (").json["analysis"]["syntax"]
    assert (
        ask(mode="inspect", language="java", source="class A {}\n").json["analysis"]["lines"] == 1
    )
    lock.acquire.return_value = False
    assert ask().status_code == 429
    lock.acquire.return_value = True
    provider.generate.side_effect = ProviderUnavailable()
    assert ask().status_code == 503
    provider.generate.side_effect = None
    lock.release.side_effect = LockNotOwnedError()
    assert ask().status_code == 503
    lock.acquire.side_effect = ConnectionError()
    assert ask().status_code == 503
