from datetime import date

import pytest

from src.fetchers import http, pypi
from src.tests.fakes import FakeResponse, make_wheel, sample, serve


def answers(name, sample_name, wheel_url, wheel=None):
    return {
        f"https://pypi.org/pypi/{name}/json": FakeResponse(data=sample(sample_name)),
        f"https://pypi.org/simple/{name}/": FakeResponse(data=sample("pypi_status.json")),
        wheel_url: wheel or FakeResponse(206, content=make_wheel(1048576, 524288)),
    }


def test_reads_the_fields(monkeypatch):
    calls, _ = serve(monkeypatch, answers("pandas", "pypi_package.json",
                                          "https://files.example/linux.whl"))
    data = pypi.fetch_package("pandas", http.new_stats())
    assert (data.name, data.version, data.summary) == ("pandas", "3.1.2", "Data structures")
    assert data.size_mb == 1.5 and data.last_release == date(2026, 11, 30)
    assert data.dependencies == {"numpy": ">=1.26", "python-dateutil": ">=2.8", "six": None}
    assert data.maintainers == ["alice", "bob"] and data.organisation is None
    assert data.is_deprecated is False and data.warnings == []
    wheel = [options for url, options in calls if url.endswith("linux.whl")][0]
    assert wheel["headers"]["Range"] == "bytes=2097152-"


def test_organisation_without_people(monkeypatch):
    serve(monkeypatch, answers("click", "pypi_organisation.json", "https://files.example/click.whl"))
    data = pypi.fetch_package("click", http.new_stats())
    assert data.organisation == "pallets" and data.maintainers == []
    assert data.dependencies == {} and data.summary is None


def test_size_that_cannot_be_downloaded_is_only_a_warning(monkeypatch):
    serve(monkeypatch, answers("click", "pypi_organisation.json",
                               "https://files.example/click.whl", FakeResponse(403)))
    data = pypi.fetch_package("click", http.new_stats())
    assert data.size_mb is None and "size" in data.warnings[0]


def test_dependencies_unknown_without_a_wheel():
    assert pypi.read_dependencies(None, has_wheel=False) is None


@pytest.mark.parametrize("status,classifiers,yanked,expected", [
    ("active", [], False, False),
    ("archived", [], False, True),
    ("deprecated", [], False, True),
    ("active", ["Development Status :: 7 - Inactive"], False, True),
    ("active", [], True, True),
])
def test_deprecation(status, classifiers, yanked, expected):
    info = {"classifiers": classifiers, "yanked": yanked}
    assert pypi.is_deprecated(info, status) is expected


def wheel(filename):
    return {"filename": filename, "packagetype": "bdist_wheel"}


def test_linux_wheel_is_chosen_before_universal():
    files = [wheel("a-1-py3-none-any.whl"), wheel("a-1-cp39-abi3-manylinux_2_28_x86_64.whl")]
    assert pypi.choose_wheel(files) is files[1]
    assert pypi.choose_wheel([wheel("a-1-cp313-cp313-manylinux_2_28_x86_64.whl")]) is None


def test_size_is_read_from_the_end_of_the_file():
    whole = make_wheel(3000, 1000)
    assert pypi.zip_unpacked_bytes(whole[-200:]) == 4000
    assert pypi.zip_unpacked_bytes(b"not a zip") is None


@pytest.mark.parametrize("known,measured,size", [
    (("8.5.1", 9.9), False, 9.9),    # same version, size stored: keep it
    (("8.5.1", None), True, 1.5),    # no size stored yet: measure
    (("8.0.0", 9.9), True, 1.5),     # new version: measure
])
def test_size_is_measured_only_when_needed(monkeypatch, known, measured, size):
    calls, _ = serve(monkeypatch, answers("click", "pypi_organisation.json",
                                          "https://files.example/click.whl"))
    data = pypi.fetch_package("click", http.new_stats(), known)
    assert data.size_mb == size and data.size_unchanged is not measured
    assert any(url.endswith(".whl") for url, _ in calls) is measured


@pytest.mark.parametrize("text,expected", [
    ("http, client ,web", ["http", "client", "web"]),
    ("data analysis", ["data", "analysis"]),
    ("", []),
    (None, []),
])
def test_keywords(text, expected):
    assert pypi.read_keywords(text) == expected
