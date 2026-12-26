from datetime import date

import pytest

from src import config
from src.fetchers import http, npm
from src.tests.fakes import FakeResponse, sample, serve

URL = f"{config.NPM_URL}/demo-lib"
DOWNLOADS = f"{config.NPM_DOWNLOADS_URL}/demo-lib"


def fetch(monkeypatch, document=None, downloads=None, name="demo-lib"):
    serve(monkeypatch, {
        f"{config.NPM_URL}/{name}": FakeResponse(data=document or sample("npm_package.json")),
        f"{config.NPM_DOWNLOADS_URL}/{name}":
            downloads or FakeResponse(data=sample("npm_downloads.json")),
    })
    return npm.fetch_package(name, http.new_stats())


def test_every_stored_field(monkeypatch):
    data = fetch(monkeypatch)
    assert (data.ecosystem, data.name, data.version) == ("npm", "demo-lib", "2.1.0")
    assert data.summary == "A demo library" and data.keywords == ["http", "client"]
    assert data.size_mb == 2.0 and data.weekly_downloads == 12345
    assert data.maintainers == ["ann_example", "zed_example"] and data.organisation is None
    assert data.last_release == date(2026, 3, 4)
    assert not data.is_deprecated and data.warnings == []


def test_only_dependencies_a_normal_install_brings_in(monkeypatch):
    assert fetch(monkeypatch).dependencies == {
        "plain": "^1.0.0", "both": "^2.0.0", "@scope/real": "^3.0.0",
        "needed-peer": ">=4", "any": None,
    }


def test_scoped_deprecated_and_missing_values(monkeypatch):
    data = fetch(monkeypatch, sample("npm_scoped.json"), name="@demo/core")
    assert data.name == "@demo/core" and data.is_deprecated and data.keywords == ["one", "two"]
    assert data.summary is None and data.size_mb is None and data.maintainers == []
    assert data.last_release is None and data.dependencies == {}
    assert data.warnings == ["size not measured"]


@pytest.mark.parametrize("answer", [FakeResponse(status=404), FakeResponse(data={})])
def test_a_failed_download_count_is_only_a_note(monkeypatch, answer):
    data = fetch(monkeypatch, downloads=answer)
    assert data.weekly_downloads is None
    assert data.warnings == ["weekly downloads not collected"]


@pytest.mark.parametrize("document", [{}, {"dist-tags": {}, "versions": {}}])
def test_no_published_version_is_an_error(monkeypatch, document):
    serve(monkeypatch, {URL: FakeResponse(data=document)})
    with pytest.raises(http.FetchError, match="no published version"):
        npm.fetch_package("demo-lib", http.new_stats())


@pytest.mark.parametrize("name", ["../secret", "a b", "a?x=1", "@only", ""])
def test_a_forbidden_name_is_never_requested(monkeypatch, name):
    calls, _ = serve(monkeypatch, {})
    with pytest.raises(http.FetchError):
        npm.fetch_package(name, http.new_stats())
    assert calls == []
