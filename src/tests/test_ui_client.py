import pytest
import requests

from src import common
from src.tests.fakes import FakeResponse
from src.ui import api_client


@pytest.fixture(autouse=True)
def no_env_file(monkeypatch):
    """Tests must not depend on the developer's .env file."""
    monkeypatch.setattr(common, "load_settings", lambda: None)
    monkeypatch.delenv("API_URL", raising=False)


def serve(monkeypatch, answer):
    calls = []

    def fake_get(url, **options):
        calls.append((url, options))
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(api_client.requests, "get", fake_get)
    return calls


def test_good_answer(monkeypatch):
    calls = serve(monkeypatch, FakeResponse(200, {"results": []}))
    reply = api_client.search("http", "npm")
    assert (reply.state, reply.data) == ("ok", {"results": []})
    url, options = calls[0]
    assert url == "http://127.0.0.1:8000/search"
    assert options == {"params": {"q": "http", "ecosystem": "npm"}, "timeout": 30}


def test_no_ecosystem_is_left_out(monkeypatch):
    calls = serve(monkeypatch, FakeResponse(200, {"results": []}))
    api_client.search("http", None)
    assert calls[0][1]["params"] == {"q": "http"}


def test_address_from_the_env_file(monkeypatch):
    monkeypatch.setattr(common, "load_settings",
                        lambda: monkeypatch.setenv("API_URL", "http://other:9000/"))
    calls = serve(monkeypatch, FakeResponse(200, {}))
    api_client.search("http", None)
    assert calls[0][0] == "http://other:9000/search"


@pytest.mark.parametrize("answer,state,message", [
    (FakeResponse(422, {"error": "Too long."}), "refused", "Too long."),
    (FakeResponse(503, {"error": "No package is ready."}), "unavailable", "No package is ready."),
    (FakeResponse(500, {"detail": "x"}), "unavailable", api_client.UNAVAILABLE),
    (FakeResponse(200, None), "unavailable", api_client.UNAVAILABLE),
    (requests.ConnectionError("http://127.0.0.1:8000 refused"), "unavailable",
     api_client.UNAVAILABLE),
    (requests.Timeout("slow"), "unavailable", api_client.UNAVAILABLE),
])
def test_problems(monkeypatch, answer, state, message):
    serve(monkeypatch, answer)
    reply = api_client.search("http", None)
    assert (reply.state, reply.data, reply.message) == (state, None, message)
    assert "127.0.0.1" not in reply.message


def test_unreadable_body(monkeypatch):
    class NotJson(FakeResponse):
        def json(self):
            raise ValueError("not JSON")

    serve(monkeypatch, NotJson())
    assert api_client.search("http", None).state == "unavailable"


def test_status(monkeypatch):
    calls = serve(monkeypatch, FakeResponse(200, {"data_updated": "2026-12-26"}))
    assert api_client.status() == "2026-12-26"
    assert calls[0] == ("http://127.0.0.1:8000/status", {"params": None, "timeout": 5})


@pytest.mark.parametrize("answer", [
    FakeResponse(503, {"error": "The database cannot be reached."}),
    requests.ConnectionError("refused"),
])
def test_status_that_fails_is_unknown(monkeypatch, answer):
    serve(monkeypatch, answer)
    assert api_client.status() is None


def test_package(monkeypatch):
    calls = serve(monkeypatch, FakeResponse(200, {"name": "@babel/core"}))
    assert api_client.package("npm", "@babel/core").state == "ok"
    assert calls[0][0] == "http://127.0.0.1:8000/packages/npm/@babel/core"
    api_client.package("pypi", "a b?c")
    assert calls[1][0].endswith("/packages/pypi/a%20b%3Fc")


@pytest.mark.parametrize("answer,state", [
    (FakeResponse(404, {"error": "This package is not tracked."}), "missing"),
    (FakeResponse(404, {"detail": "Not Found"}), "unavailable"),  # an API without this address
    (requests.ConnectionError("refused"), "unavailable"),
])
def test_package_problems(monkeypatch, answer, state):
    serve(monkeypatch, answer)
    assert api_client.package("pypi", "x").state == state
