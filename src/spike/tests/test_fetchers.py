import pytest
import requests

from src.spike import fetchers
from src.spike.tests.fakes import FakeResponse, make_wheel, sample


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(fetchers.time, "sleep", lambda seconds: None)


def serve(monkeypatch, answers):
    """Answer each request from a URL -> response (or list of responses) table."""
    calls = []

    def fake_request(method, url, **kwargs):
        calls.append((method, url, kwargs))
        answer = answers[url]
        if isinstance(answer, list):
            answer = answer.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(fetchers.requests, "request", fake_request)
    return calls


def pypi_answers(name, sample_name, wheel_url):
    return {
        f"https://pypi.org/pypi/{name}/json": FakeResponse(data=sample(sample_name)),
        f"https://pypi.org/simple/{name}/": FakeResponse(data=sample("pypi_status.json")),
        wheel_url: FakeResponse(206, content=make_wheel([1048576, 524288])),
    }


def test_reads_pypi_fields(monkeypatch):
    calls = serve(monkeypatch, pypi_answers(
        "pandas", "pypi_package.json", "https://files.example/linux.whl"))
    stats = fetchers.new_stats()
    package = fetchers.fetch_pypi("pandas", stats)
    assert package == {
        "ecosystem": "pypi", "name": "pandas", "version": "3.1.2",
        "summary": "Data structures for data analysis", "keywords": ["data", "analysis"],
        "unpacked_size_mb": 1.5, "maintainers": ["alice", "bob"], "organization": None,
        "dependencies": ["numpy", "python-dateutil"], "last_release": "2026-11-30",
        "deprecated": False, "vulnerabilities": None,
    }
    assert stats["downloaded_bytes"] > 0
    wheel_call = [c for c in calls if c[1].endswith("linux.whl")][0]
    assert wheel_call[2]["headers"]["Range"] == "bytes=0-"  # smaller than 1 MB
    assert wheel_call[2]["headers"]["User-Agent"] == "package-intelligence-spike"


def test_organization_and_null_dependencies(monkeypatch):
    serve(monkeypatch, pypi_answers(
        "click", "pypi_organization.json", "https://files.example/click.whl"))
    package = fetchers.fetch_pypi("click", fetchers.new_stats())
    assert package["organization"] == "pallets" and package["maintainers"] is None
    assert package["dependencies"] == [] and package["keywords"] is None


def test_null_dependencies_without_a_wheel_are_unknown():
    assert fetchers.pypi_dependencies(None, has_wheel=False) is None
    assert fetchers.pypi_dependencies(None, has_wheel=True) == []


@pytest.mark.parametrize("status,classifiers,yanked,expected", [
    ("active", [], False, False),
    ("archived", [], False, True),
    ("deprecated", [], False, True),
    ("active", ["Development Status :: 7 - Inactive"], False, True),
    ("active", [], True, True),
])
def test_pypi_deprecation(status, classifiers, yanked, expected):
    info = {"classifiers": classifiers, "yanked": yanked}
    assert fetchers.pypi_deprecated(info, status) is expected


@pytest.mark.parametrize("size,expected", [
    (500, "bytes=0-"),
    (3 * 1048576, "bytes=2097152-"),
])
def test_range_never_asks_for_more_than_the_file_has(monkeypatch, size, expected):
    # PyPI answers HTTP 416 when asked for "the last 1 MB" of a smaller file.
    calls = serve(monkeypatch, {"u": FakeResponse(206, content=make_wheel([1]))})
    fetchers.wheel_size_mb({"url": "u", "size": size}, fetchers.new_stats())
    assert calls[0][2]["headers"]["Range"] == expected


def wheel(filename):
    return {"filename": filename, "packagetype": "bdist_wheel"}


def test_linux_wheel_is_chosen_before_universal():
    files = [wheel("a-1-py3-none-any.whl"),
             wheel("a-1-cp313-cp313-manylinux_2_28_x86_64.whl"),
             wheel("a-1-cp313-abi3-manylinux_2_28_x86_64.whl"),
             wheel("a-1-cp39-abi3-manylinux_2_28_x86_64.whl")]
    assert fetchers.choose_wheel(files)["filename"].startswith("a-1-cp39-abi3")
    assert fetchers.choose_wheel(files[:3])["filename"] == "a-1-py3-none-any.whl"
    assert fetchers.choose_wheel(files[1:2]) is None


def test_size_is_read_from_the_end_of_the_file():
    whole = make_wheel([3000, 1000], padding=50000)
    assert fetchers.zip_unpacked_bytes(whole[-2000:]) == 54000


def test_size_is_unknown_if_the_file_list_is_cut_off():
    assert fetchers.zip_unpacked_bytes(make_wheel([10] * 200)[-500:]) is None


def test_reads_npm_fields(monkeypatch):
    serve(monkeypatch, {"https://registry.npmjs.org/request":
                        FakeResponse(data=sample("npm_deprecated.json"))})
    package = fetchers.fetch_npm("request", fetchers.new_stats())
    assert package["dependencies"] == ["needed", "qs", "uuid"]
    assert package["unpacked_size_mb"] == 2.0
    assert package["maintainers"] == ["carol", "dan"]
    assert package["last_release"] == "2020-02-11"
    assert package["deprecated"] is True


def test_retries_then_succeeds(monkeypatch):
    calls = serve(monkeypatch, {"u": [requests.ConnectionError("down"), FakeResponse(500),
                                      FakeResponse(data={})]})
    fetchers.request("u", fetchers.new_stats())
    assert len(calls) == 3


def test_gives_up_after_three_tries(monkeypatch):
    calls = serve(monkeypatch, {"u": FakeResponse(503)})
    with pytest.raises(fetchers.FetchError):
        fetchers.request("u", fetchers.new_stats())
    assert len(calls) == 3


def test_rate_limit_is_recorded_even_if_a_retry_works(monkeypatch):
    serve(monkeypatch, {"u": [FakeResponse(429), FakeResponse(data={})]})
    stats = fetchers.new_stats()
    fetchers.request("u", stats)
    assert stats["rate_limited"] == ["u"]


def test_missing_package_is_not_retried(monkeypatch):
    calls = serve(monkeypatch, {"u": FakeResponse(404)})
    with pytest.raises(fetchers.FetchError, match="not found"):
        fetchers.request("u", fetchers.new_stats())
    assert len(calls) == 1


def test_vulnerabilities_follow_pages_and_get_severity(monkeypatch):
    base = "https://api.osv.dev/v1"
    calls = serve(monkeypatch, {
        f"{base}/querybatch": [FakeResponse(data=sample("osv_batch.json")),
                               FakeResponse(data=sample("osv_batch_page2.json"))],
        f"{base}/vulns/GHSA-word": FakeResponse(data=sample("osv_word.json")),
        f"{base}/vulns/GHSA-code": FakeResponse(data=sample("osv_code.json")),
    })
    packages = [{"ecosystem": "pypi", "name": "a", "version": "1"},
                {"ecosystem": "npm", "name": "b", "version": "2"}]
    result = fetchers.add_vulnerabilities(packages, fetchers.new_stats())
    assert result[0]["vulnerabilities"] == [
        {"id": "GHSA-word", "severity": "MODERATE"},
        {"id": "GHSA-code", "severity": "CVSS:4.0/AV:L"},
    ]
    assert result[1]["vulnerabilities"] == []
    assert calls[1][2]["json"]["queries"][0]["page_token"] == "page2"
