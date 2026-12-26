from datetime import date, timedelta

import pytest

from src.risk import parts

TODAY = date(2026, 6, 1)


@pytest.mark.parametrize("severities,points,text", [
    ([], 0, "No open vulnerabilities"),
    (["low"], 5, "1 low open vulnerability"),
    (["medium"], 15, "1 medium open vulnerability"),
    (["high"], 25, "1 high open vulnerability"),
    (["critical"], 35, "1 critical open vulnerability"),
    (["low", "high"], 30, "2 open vulnerabilities (1 high, 1 low)"),
    (["high", "high"], 35, "2 open vulnerabilities (2 high)"),
    (["unknown"], 15, "1 open vulnerability (severity unknown, counted as medium)"),
])
def test_vulnerabilities(severities, points, text):
    value, reason = parts.vulnerabilities(severities)
    assert value * 35 == pytest.approx(points) and reason == text


@pytest.mark.parametrize("count,organisation,expected", [
    (1, False, 1), (2, False, 0.5), (3, False, 0), (40, False, 0),
    (1, True, 0), (0, True, 0), (0, False, None),
])
def test_maintainers(count, organisation, expected):
    assert parts.maintainers(count, organisation)[0] == expected


@pytest.mark.parametrize("days,expected", [
    (0, 0), (365, 0), (730, 0.5), (1095, 1), (4000, 1),
])
def test_staleness(days, expected):
    value, _ = parts.staleness(TODAY - timedelta(days=days), TODAY)
    assert value == pytest.approx(expected, abs=0.01)


@pytest.mark.parametrize("days,text", [
    (10, "Last release this month"), (45, "Last release 1 month ago"),
    (100, "Last release 3 months ago"), (366, "Last release 1 year ago"),
    (900, "Last release 2 years 5 months ago"),
])
def test_age_in_words(days, text):
    assert parts.staleness(TODAY - timedelta(days=days), TODAY)[1] == text


@pytest.mark.parametrize("count,levels,expected", [
    (0, 0, 0), (25, 5, 0.75), (50, 5, 1), (500, 30, 1), (1, 1, 0.11),
])
def test_depth(count, levels, expected):
    assert parts.depth(count, levels)[0] == pytest.approx(expected)


def test_depth_reason():
    assert parts.depth(12, 2)[1] == "12 packages in the tree, 2 levels"
    assert parts.depth(1, 1)[1] == "1 package in the tree, 1 level"
    assert parts.depth(0, 0)[1] == "No dependencies"


def test_deprecation():
    assert parts.deprecation(True) == (1, "Marked deprecated")
    assert parts.deprecation(False) == (0, "Not deprecated")


@pytest.mark.parametrize("result", [
    parts.vulnerabilities(None), parts.maintainers(0, False), parts.staleness(None, TODAY),
    parts.depth(None, None),
])
def test_unknown_values_say_so(result):
    value, reason = result
    assert value is None and reason.startswith("Unknown (") and reason.endswith("left out")


def test_depth_from_an_earlier_version_says_so():
    assert parts.depth(1, 1, "2.8.0")[1] == "1 package in the tree, 1 level (from version 2.8.0)"
    assert parts.depth(0, 0, "2.8.0")[1] == "No dependencies (from version 2.8.0)"
