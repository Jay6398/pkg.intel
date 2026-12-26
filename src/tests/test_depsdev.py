import pytest

from src import config
from src.fetchers import depsdev, http
from src.tests.fakes import FakeResponse, sample, serve

BASE = f"{config.DEPSDEV_URL}/systems"


def tree(monkeypatch, response, ecosystem="pypi", name="requests", version="1.0",
         address=f"{BASE}/pypi/packages/requests/versions/1.0:dependencies"):
    serve(monkeypatch, {address: response})
    return depsdev.dependency_tree(ecosystem, name, version, http.new_stats())


def test_packages_and_levels_with_a_loop(monkeypatch):
    # The shortest way to each package counts: a and c are level 1, b is level 2.
    assert tree(monkeypatch, FakeResponse(data=sample("depsdev_tree.json"))) == (3, 2)


def test_no_dependencies(monkeypatch):
    data = {"nodes": [{"relation": "SELF"}], "edges": []}
    assert tree(monkeypatch, FakeResponse(data=data)) == (0, 0)


def test_scoped_names_are_encoded(monkeypatch):
    address = f"{BASE}/npm/packages/%40types%2Fnode/versions/1.0:dependencies"
    data = {"nodes": [{}], "edges": []}
    assert tree(monkeypatch, FakeResponse(data=data), "npm", "@types/node",
                address=address) == (0, 0)


@pytest.mark.parametrize("response", [
    FakeResponse(404),
    FakeResponse(data={"nodes": [{}], "edges": [], "error": "could not resolve"}),
])
def test_no_usable_answer_is_unknown(monkeypatch, response):
    assert tree(monkeypatch, response) is None


def test_other_failures_raise(monkeypatch):
    with pytest.raises(http.FetchError):
        tree(monkeypatch, FakeResponse(503))


PACKAGE = f"{BASE}/pypi/packages/requests"
ONE_PACKAGE = {"nodes": [{}], "edges": []}


def address(version):
    return f"{PACKAGE}/versions/{version}:dependencies"


def versions(*numbers):
    return FakeResponse(data={"versions": [{"versionKey": {"version": n}} for n in numbers]})


def newest(monkeypatch, table, current="2.0", newer_than=None):
    calls, _ = serve(monkeypatch, table)
    found = depsdev.newest_tree("pypi", "requests", current, http.new_stats(), newer_than)
    return found, [url for url, _ in calls]


def test_the_current_version_is_used_when_known(monkeypatch):
    found, calls = newest(monkeypatch, {address("2.0"): FakeResponse(data=ONE_PACKAGE)})
    assert found == ("2.0", 0, 0) and calls == [address("2.0")]


def test_else_the_newest_earlier_stable_version(monkeypatch):
    found, calls = newest(monkeypatch, {
        address("2.0"): FakeResponse(404),
        PACKAGE: versions("1.2", "3.0", "1.10", "1.11rc1", "2.0", "odd-one", "1.9"),
        address("1.10"): FakeResponse(404),
        address("1.9"): FakeResponse(data=ONE_PACKAGE),
    })
    assert found == ("1.9", 0, 0)
    assert calls == [address("2.0"), PACKAGE, address("1.10"), address("1.9")]


def test_only_versions_above_the_stored_one_are_tried(monkeypatch):
    found, calls = newest(monkeypatch, {
        address("2.0"): FakeResponse(404), PACKAGE: versions("1.8", "1.9"),
        address("1.9"): FakeResponse(404),
    }, newer_than="1.8")
    assert found is None and calls[-1] == address("1.9")


def test_the_search_for_an_earlier_version_is_limited(monkeypatch):
    monkeypatch.setattr(config, "MAX_EARLIER_VERSIONS", 2)
    table = {address("2.0"): FakeResponse(404), PACKAGE: versions("1.1", "1.2", "1.3")}
    table.update({address(v): FakeResponse(404) for v in ("1.2", "1.3")})
    assert newest(monkeypatch, table)[0] is None


def test_a_package_deps_dev_does_not_know(monkeypatch):
    table = {address("2.0"): FakeResponse(404), PACKAGE: FakeResponse(404)}
    assert newest(monkeypatch, table)[0] is None
