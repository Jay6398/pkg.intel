import pytest

from src import config
from src.fetchers import http, top_packages
from src.tests.fakes import SAMPLES, FakeResponse, sample, serve

URL = "https://hugovk.dev/top-pypi-packages/top-pypi-packages.min.json"


def test_returns_the_first_names_normalised(monkeypatch):
    serve(monkeypatch, {URL: FakeResponse(data=sample("top_packages.json"))})
    rows = top_packages.fetch_top_packages(http.new_stats(), 2)
    assert rows == [("boto3", 300), ("typing-extensions", 200)]


@pytest.mark.parametrize("data", [{"rows": []}, {}, {"rows": [{"project": "a"}] * 5}, []])
def test_short_or_unexpected_list_is_an_error(monkeypatch, data):
    serve(monkeypatch, {URL: FakeResponse(data=data)})
    with pytest.raises(http.FetchError):
        top_packages.fetch_top_packages(http.new_stats(), 3)


def serve_npm(monkeypatch, content):
    serve(monkeypatch, {config.NPM_RANKING_URL: FakeResponse(content=content)})


def test_npm_ranking_is_read_in_order(monkeypatch):
    serve_npm(monkeypatch, (SAMPLES / "npm_top.js").read_bytes())
    rows = top_packages.fetch_top_npm_packages(http.new_stats(), 3)
    assert rows == [("typescript", None), ("react", None), ("@types/node", None)]


@pytest.mark.parametrize("content", [
    b"export const topDependent = [\n  'a'\n]\n",  # too short
    b"<html>not the list</html>",
    b"export const topDependent = [\n  'a',\n  '../x',\n  'b'\n]\n",  # forbidden name
])
def test_a_short_or_unsafe_npm_ranking_is_an_error(monkeypatch, content):
    serve_npm(monkeypatch, content)
    with pytest.raises(http.FetchError):
        top_packages.fetch_top_npm_packages(http.new_stats(), 3)
