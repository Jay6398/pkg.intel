import pytest
import requests

from src.fetchers import http
from src.tests.fakes import FakeResponse, serve


def get(url="u"):
    return http.request(url, http.new_stats())


def test_identifies_itself_and_pauses(monkeypatch):
    calls, waits = serve(monkeypatch, {"u": FakeResponse()})
    get()
    assert calls[0][1]["headers"]["User-Agent"] == "package-intelligence"
    assert calls[0][1]["timeout"] == 30 and waits == [0.5]


def test_retries_then_succeeds(monkeypatch):
    calls, _ = serve(monkeypatch, {"u": [requests.ConnectionError(), FakeResponse(500),
                                         FakeResponse()]})
    get()
    assert len(calls) == 3


def test_gives_up_after_three_tries(monkeypatch):
    calls, _ = serve(monkeypatch, {"u": FakeResponse(503)})
    with pytest.raises(http.FetchError, match="503"):
        get()
    assert len(calls) == 3


@pytest.mark.parametrize("header,longest", [("7", 7), ("9999", 60), ("soon", 4.5)])
def test_retry_after_is_respected_up_to_a_limit(monkeypatch, header, longest):
    _, waits = serve(monkeypatch, {"u": [FakeResponse(429, headers={"Retry-After": header}),
                                         FakeResponse()]})
    stats = http.new_stats()
    http.request("u", stats)
    assert stats["rate_limited"] == ["u"]
    assert max(waits) == (longest if header != "soon" else 2.5)


def test_not_found_is_not_retried(monkeypatch):
    calls, _ = serve(monkeypatch, {"u": FakeResponse(404)})
    with pytest.raises(http.FetchError, match="not found"):
        get()
    assert len(calls) == 1


def test_one_connection_is_reused(monkeypatch):
    used = []
    monkeypatch.setattr(http.requests.Session, "get",
                        lambda self, url, **options: used.append(self) or FakeResponse())
    monkeypatch.setattr(http.time, "sleep", lambda seconds: None)
    stats = http.new_stats()
    http.request("a", stats)
    http.request("b", stats)
    assert used[0] is used[1] is stats["session"]


def test_a_json_body_is_sent_with_post(monkeypatch):
    calls, waits = serve(monkeypatch, {"u": [FakeResponse(500), FakeResponse()]})
    http.request("u", http.new_stats(), json={"a": 1})
    assert [options["json"] for _, options in calls] == [{"a": 1}, {"a": 1}]
    assert all(options["method"] == "POST" for _, options in calls)
    assert waits == [0.5, 2.5]  # the same pauses as for GET
