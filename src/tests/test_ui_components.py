from datetime import date

import pytest

from src import config
from src.ui import components, theme

TODAY = date(2026, 12, 26)


def result(**changes):
    values = {
        "ecosystem": "pypi", "name": "httpx", "summary": "An HTTP client.", "size_mb": 0.3,
        "direct_dependency_count": 4, "risk_score": 12, "risk_label": "low",
        "risk_reasons": [{"part": "staleness", "points": 0, "text": "Last release this month"},
                         {"part": "depth", "points": None, "text": "Tree not known"}],
        "last_release": "2026-12-12",
    }
    return {**values, **changes}


@pytest.mark.parametrize("mb,text", [
    (28.2, "28 MB"), (0.34, "0.3 MB"), (0.01, "<0.1 MB"), (None, "size unknown")])
def test_size(mb, text):
    assert components.size_text(mb) == text


@pytest.mark.parametrize("count,text", [(0, "0 deps"), (1, "1 dep"), (None, "deps unknown")])
def test_dependencies(count, text):
    assert components.deps_text(count) == text


@pytest.mark.parametrize("released,text", [
    ("2026-12-26", "today"), ("2026-12-23", "3d ago"), ("2026-12-12", "2w ago"),
    ("2026-11-26", "4w ago"), ("2026-09-20", "3mo ago"), ("2025-12-30", "11mo ago"), ("2023-12-01", "3y ago"),
    (None, "release unknown")])
def test_age(released, text):
    assert components.age_text(released, TODAY) == text


@pytest.mark.parametrize("score,label,word", [
    (12, "low", "LOW"), (45, "medium", "MED"), (80, "high", "HIGH")])
def test_risk_ring_has_number_label_and_colour(score, label, word):
    ring = components.risk_ring(score, label)
    assert f">{score}<" in ring and f">{word}<" in ring
    assert f"risk-{label}" in ring and f"--arc:{score}%" in ring


def test_score_of_zero_is_a_score():
    assert ">0<" in components.risk_ring(0, "low")


def test_not_scored_card():
    card = components.card(result(risk_score=None, risk_label="not scored", risk_reasons=[]), TODAY)
    assert "NOT SCORED" in card and "Why this score" not in card


def test_card_lists_every_reason():
    card = components.card(result(), TODAY)
    assert "Why this score" in card and "<details>" in card
    assert "Last release this month" in card and "+0" in card
    assert "Tree not known" in card and ">?<" in card
    assert "0.3 MB · 4 deps · 2w ago" in card


def test_unknown_values_on_a_card():
    card = components.card(result(summary=None, size_mb=None, direct_dependency_count=None,
                                  last_release=None), TODAY)
    for words in ("No summary", "size unknown", "deps unknown", "release unknown"):
        assert words in card


def test_text_from_packages_is_not_markup():
    bad = "<img src=x onerror=alert(1)>"
    reasons = [{"part": "depth", "points": 1, "text": bad}]
    card = components.card(result(name=bad, summary=bad, ecosystem=bad, risk_reasons=reasons), TODAY)
    for html in (card, components.message(bad)):
        assert "<img" not in html and "&lt;img" in html


def test_match_count():
    assert "1 match<" in components.match_count(1)
    assert "4 matches<" in components.match_count(4)


def test_header_date():
    logo = config.ROOT_DIR / "assets" / "brand" / "svg" / "logo-horizontal-dark-mode.svg"
    html = components.header(logo, "2026-12-06")
    assert "synced 6 Dec 2026" in html and "data:image/svg+xml;base64," in html
    assert "last update unknown" in components.header(logo, None)


def test_a_card_name_opens_its_page_and_keeps_the_search():
    card = components.card(result(), TODAY, "http client", "pypi")
    assert 'href="?package=pypi%2Fhttpx&amp;q=http+client&amp;ecosystem=pypi"' in card


def test_the_whole_card_is_the_link_but_the_reasons_still_open():
    css = theme.STYLES.read_text(encoding="utf-8")
    assert ".card a.name::after" in css and ".card details { position: relative; z-index: 1;" in css
