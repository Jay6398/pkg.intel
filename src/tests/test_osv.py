import copy
from datetime import date

import pytest

from src import config
from src.fetchers import http, osv
from src.tests.fakes import FakeResponse, sample, serve

BATCH = f"{config.OSV_URL}/querybatch"
GHSA = "GHSA-aaaa-bbbb-cccc"
PYSEC = "PYSEC-2019-1"
JINJA = ("pypi", "jinja2", "2.10")
RICH = ("pypi", "rich", "1.0")


def detail(vulnerability_id):
    return f"{config.OSV_URL}/vulns/{vulnerability_id}"


def answers(**changes):
    """The batch answer and both records, which describe the same issue."""
    table = {
        BATCH: FakeResponse(data=sample("osv_batch.json")),
        detail(GHSA): FakeResponse(data=sample("osv_vuln_ghsa.json")),
        detail(PYSEC): FakeResponse(data=sample("osv_vuln_pysec.json")),
    }
    return {**table, **changes}


def find(monkeypatch, table, packages=(JINJA, RICH)):
    calls, _ = serve(monkeypatch, table)
    return osv.find(list(packages), http.new_stats()), calls


def record(vulnerability_id="X-1", **changes):
    return {"id": vulnerability_id, **changes}


def test_two_records_of_one_issue_count_once(monkeypatch):
    found, _ = find(monkeypatch, answers())
    assert found[("pypi", "rich")] == []
    assert found[("pypi", "jinja2")] == [osv.Vulnerability(
        GHSA, "high", ">=0,<2.10.1", "2.10.1", date(2019, 4, 7))]


def test_the_batch_asks_about_each_version(monkeypatch):
    _, calls = find(monkeypatch, answers())
    assert calls[0][1]["json"]["queries"][0] == {
        "package": {"name": "jinja2", "ecosystem": "PyPI"}, "version": "2.10"}


def test_further_pages_are_followed(monkeypatch):
    pages = [
        FakeResponse(data={"results": [{"vulns": [{"id": GHSA}], "next_page_token": "t"}]}),
        FakeResponse(data={"results": [{"vulns": [{"id": PYSEC}]}]}),
    ]
    found, calls = find(monkeypatch, answers(**{BATCH: pages}), [JINJA])
    assert len(found[("pypi", "jinja2")]) == 1
    assert calls[1][1]["json"]["queries"][0]["page_token"] == "t"


def test_each_id_is_asked_once(monkeypatch):
    batch = {"results": [{"vulns": [{"id": GHSA}]}, {"vulns": [{"id": GHSA}]}]}
    _, calls = find(monkeypatch, answers(**{BATCH: FakeResponse(data=batch)}))
    assert [url for url, _ in calls] == [BATCH, detail(GHSA)]


def test_a_failed_record_only_affects_its_packages(monkeypatch):
    found, _ = find(monkeypatch, answers(**{detail(PYSEC): FakeResponse(404)}))
    assert list(found) == [("pypi", "rich")]


def test_a_failed_batch_raises(monkeypatch):
    with pytest.raises(http.FetchError):
        find(monkeypatch, answers(**{BATCH: FakeResponse(400)}))


def test_withdrawn_records_are_left_out():
    assert osv.merge([record(withdrawn="2020-01-01T00:00:00Z")], *JINJA) == []


def test_records_linked_through_an_alias_become_one():
    linked = [record("A-1", aliases=["CVE-1"]), record("B-1", aliases=["CVE-2"]),
              record("C-1", aliases=["CVE-1", "CVE-2"])]
    assert [v.osv_id for v in osv.merge(linked, *JINJA)] == ["A-1"]


@pytest.mark.parametrize("stated,expected", [
    ("CRITICAL", "critical"), ("MODERATE", "medium"), ("LOW", "low"),
    ("weird", "unknown"), (None, "unknown"),
])
def test_severity_words(stated, expected):
    data = record(database_specific={"severity": stated})
    assert osv.merge([data], *JINJA)[0].severity == expected


def with_events(*events, name="jinja2"):
    data = copy.deepcopy(sample("osv_vuln_ghsa.json"))
    data["affected"][0]["package"]["name"] = name
    data["affected"][0]["ranges"][0]["events"] = list(events)
    return data


@pytest.mark.parametrize("events,affected,fixed", [
    ([{"introduced": "0"}, {"fixed": "1.0"}, {"introduced": "2.0"}, {"fixed": "2.11"}],
     ">=0,<1.0 || >=2.0,<2.11", "2.11"),
    ([{"introduced": "2.0"}, {"last_affected": "2.10"}], ">=2.0,<=2.10", None),
    ([{"introduced": "0"}], ">=0", None),
    ([{"introduced": "0"}, {"fixed": "not-a-version"}], ">=0,<not-a-version", None),
])
def test_affected_ranges_and_fixed_version(events, affected, fixed):
    found = osv.merge([with_events(*events)], *JINJA)[0]
    assert (found.affected_versions, found.fixed_version) == (affected, fixed)


def test_names_are_compared_by_the_rules_of_pypi():
    data = with_events({"introduced": "0"}, name="Jinja2")
    assert osv.merge([data], *JINJA)[0].affected_versions == ">=0"


def test_entries_for_other_packages_are_ignored():
    data = with_events({"introduced": "0"}, name="other")
    found = osv.merge([data], *JINJA)[0]
    assert (found.affected_versions, found.fixed_version) == (None, None)
