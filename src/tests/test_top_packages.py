import pytest

from src.fetchers import http, top_packages
from src.tests.fakes import FakeResponse, sample, serve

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
