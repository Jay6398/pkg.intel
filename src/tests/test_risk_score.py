from datetime import date, timedelta

import pytest

from src.risk import config, score

TODAY = date(2026, 6, 1)


def facts(**changes):
    """A healthy package: nothing adds any risk."""
    values = {
        "severities": [], "maintainers": 3, "organisation": False, "last_release": TODAY,
        "package_count": 0, "levels": 0, "deprecated": False,
    }
    return score.Facts(**{**values, **changes})


def points(reasons):
    return {reason["part"]: reason["points"] for reason in reasons}


def test_healthy_package():
    total, reasons = score.score(facts(), TODAY)
    assert total == 0 and [r["part"] for r in reasons] == list(config.WEIGHTS)


def test_weighted_sum():
    # One maintainer 20, three years old 20, deprecated 10.
    total, reasons = score.score(facts(
        maintainers=1, last_release=TODAY - timedelta(days=1095), deprecated=True), TODAY)
    assert total == 50
    assert points(reasons) == {"vulnerabilities": 0, "maintainers": 20, "staleness": 20,
                               "depth": 0, "deprecation": 10}


def test_unknown_parts_are_left_out_and_the_rest_scaled_up():
    total, reasons = score.score(facts(maintainers=1, severities=None), TODAY)
    assert total == 31  # 20 of the 65 points that could be measured
    assert points(reasons)["vulnerabilities"] is None and points(reasons)["maintainers"] == 31


def test_the_score_is_a_whole_number():
    total, _ = score.score(facts(package_count=1, levels=1), TODAY)
    assert total == 2 and isinstance(total, int)  # 0.11 of 15 points


@pytest.mark.parametrize("severity,minimum", [("critical", 67), ("high", 34)])
def test_serious_vulnerabilities_set_a_minimum(severity, minimum):
    total, reasons = score.score(facts(severities=[severity]), TODAY)
    assert total == minimum
    assert reasons[0]["text"].endswith(f"; score raised to the minimum of {minimum}")


def test_a_score_already_above_the_minimum_is_not_changed():
    total, reasons = score.score(
        facts(severities=["high"], maintainers=1, deprecated=True), TODAY)
    assert total == 55 and "raised" not in reasons[0]["text"]


@pytest.mark.parametrize("total,label", [
    (None, "not scored"), (0, "low"), (33, "low"), (34, "medium"), (66, "medium"),
    (67, "high"), (100, "high"),
])
def test_labels(total, label):
    assert score.label(total) == label


def test_changed_settings_are_used(monkeypatch):
    monkeypatch.setattr(config, "WEIGHTS", {**config.WEIGHTS, "deprecation": 100})
    monkeypatch.setattr(config, "HIGH_FROM", 40)
    total, _ = score.score(facts(deprecated=True), TODAY)
    assert total == 53 and score.label(total) == "high"
