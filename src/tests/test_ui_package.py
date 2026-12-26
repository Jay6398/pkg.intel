from datetime import date

import pytest
from streamlit.testing.v1 import AppTest

from src import config
from src.ui import api_client, package_parts

PAGE = str(config.ROOT_DIR / "src" / "ui" / "app.py")
TODAY = date(2026, 12, 26)


def reason(part, points, most, text):
    return {"part": part, "points": points, "max": most, "text": text}


def details(**changes):
    values = {
        "ecosystem": "pypi", "name": "httpx", "loaded": True, "version": "1.0",
        "summary": "An HTTP client.", "size_mb": 28.0, "direct_dependency_count": 4,
        "last_release": "2026-12-12", "risk_score": 14, "risk_label": "low",
        "risk_reasons": [
            reason("vulnerabilities", 0, 35, "No open vulnerabilities"),
            reason("maintainers", 10, 20, "2 maintainers"),
            reason("staleness", 0, 20, "Last release this month"),
            reason("depth", 4, 15, "6 packages in the tree, 2 levels"),
            reason("deprecation", 0, 10, "Not deprecated")],
    }
    return {**values, **changes}


def test_tiles():
    html = package_parts.tiles(details(), TODAY)
    for words in ("28 MB", ">4<", "2w ago", ">14<", ">LOW<"):
        assert words in html


def test_unknown_tiles():
    html = package_parts.tiles(details(size_mb=None, direct_dependency_count=None,
                                       last_release=None, risk_score=None,
                                       risk_label="not scored", risk_reasons=[]), TODAY)
    for words in ("size unknown", "deps unknown", "release unknown", "NOT SCORED"):
        assert words in html


def test_the_sentence_names_the_two_biggest_parts():
    assert package_parts.sentence(details()) == (
        "Low risk. 2 maintainers. 6 packages in the tree, 2 levels.")
    nothing = [reason("depth", 0, 15, "No dependencies")]
    assert "No risk found" in package_parts.sentence(details(risk_reasons=nothing))
    assert package_parts.sentence(details(risk_score=None)) == "Not scored yet."


def test_five_score_bars():
    html = package_parts.score_card(details()["risk_reasons"])
    for words in ("Vulnerabilities", "Maintainers", "Staleness", "Dependency depth",
                  "Deprecation", "+10", "width:50%"):
        assert words in html
    unknown = package_parts.score_card([reason("depth", None, None, "Tree not known")])
    assert ">?<" in unknown and "width:0%" in unknown


@pytest.mark.parametrize("ecosystem,command", [
    ("pypi", "pip install httpx"), ("npm", "npm install httpx")])
def test_install_command(ecosystem, command):
    html = package_parts.install_box(details(ecosystem=ecosystem))
    assert command in html and f'data-text="{command}"' in html


def test_text_from_packages_is_not_markup():
    bad = '"><img src=x onerror=alert(1)>'
    data = details(name=bad, summary=bad, version=bad,
                   risk_reasons=[reason("depth", 1, 15, bad)])
    html = (package_parts.heading(data) + package_parts.install_box(data)
            + package_parts.score_card(data["risk_reasons"]) + package_parts.tiles(data, TODAY))
    assert "<img" not in html


@pytest.fixture
def served(monkeypatch):
    """A pretend API. Set served[0] to the reply to give."""
    replies = [api_client.Reply("ok", data=details())]
    asked = []

    def package(ecosystem, name):
        asked.append((ecosystem, name))
        return replies[0]

    monkeypatch.setattr(api_client, "package", package)
    monkeypatch.setattr(api_client, "status", lambda: None)
    replies.append(asked)
    return replies


def page(**address):
    app = AppTest.from_file(PAGE, default_timeout=30)
    for key, value in address.items():
        app.query_params[key] = value
    return app.run()


def drawn(app):
    bodies = [element.proto.body for element in app.get("html")]
    return "".join(body for body in bodies if not body.startswith("<style>"))


def test_the_package_page(served):
    app = page(package="pypi/httpx", q="http client", ecosystem="pypi")
    html = drawn(app)
    assert not app.exception and served[1] == [("pypi", "httpx")]
    for words in ("httpx", "An HTTP client.", "pip install httpx", "Why this score"):
        assert words in html
    assert "q=http+client" in html and "Back to results" in html


@pytest.mark.parametrize("address", ["rubygems/rails", "pypi/../search"])
def test_an_unsafe_address_never_reaches_the_api(served, address):
    app = page(package=address)
    assert served[1] == [] and "not tracked" in drawn(app)


@pytest.mark.parametrize("state,words", [
    ("missing", "This package is not tracked."),
    ("unavailable", api_client.PACKAGE_UNAVAILABLE),
])
def test_problems(served, state, words):
    served[0] = api_client.Reply(state, message=words)
    html = drawn(page(package="pypi/httpx"))
    assert words in html and "Back to results" in html


def test_a_name_only_package(served):
    served[0] = api_client.Reply("ok", data=details(loaded=False, risk_score=None))
    html = drawn(page(package="pypi/httpx"))
    assert "known by name only" in html
    assert "pip install" not in html and "Why this score" not in html
