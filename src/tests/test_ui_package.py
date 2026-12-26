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
        "maintainers": [{"name": "ann", "organisation": False}],
        "vulnerabilities_checked": True, "vulnerabilities": [], "similar": [],
    }
    return {**values, **changes}


def test_tiles():
    html = package_parts.tiles(details(), TODAY)
    for words in ("28<small> MB</small>", ">4<", "2w<small> ago</small>", ">14<", ">LOW<"):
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
    monkeypatch.setattr(api_client, "graph",
                        lambda e, n: api_client.Reply("ok", data=graph_data()))
    monkeypatch.setattr(api_client, "blast_radius",
                        lambda e, n: api_client.Reply("ok", data=blast_data()))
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


def test_vulnerabilities():
    found = [{"id": "GHSA-a", "severity": "high", "fixed_version": "2.0"},
             {"id": "GHSA-b", "severity": "low", "fixed_version": None}]
    html = package_parts.vulnerability_card(details(vulnerabilities_checked=True,
                                                    vulnerabilities=found))
    for words in ("GHSA-a", ">high<", "fixed in 2.0", "no fixed version yet"):
        assert words in html


def test_none_known_is_not_the_same_as_not_checked():
    none = package_parts.vulnerability_card(details(vulnerabilities_checked=True,
                                                    vulnerabilities=[]))
    unchecked = package_parts.vulnerability_card(details(vulnerabilities_checked=False,
                                                         vulnerabilities=[]))
    assert "No known vulnerabilities." in none and "Not checked" not in none
    assert "Not checked for this version yet." in unchecked and "No known" not in unchecked


def test_maintainers():
    html = package_parts.maintainer_card([{"name": "<b>x", "organisation": True}])
    assert "&lt;b&gt;x" in html and "organisation" in html
    assert "No maintainers published." in package_parts.maintainer_card([])


def graph_node(name, level, **changes):
    values = {"name": name, "level": level, "dependencies": "known", "risk_score": None,
              "risk_label": "not scored"}
    return {**values, **changes}


def graph_data(**changes):
    values = {
        "nodes": [graph_node("httpx", 0), graph_node("idna", 1), graph_node("deep", 2)],
        "links": [{"from": "httpx", "to": "idna"}, {"from": "idna", "to": "deep"}],
        "truncated": False,
    }
    return {**values, **changes}


def blast_data():
    return {"total": 1, "direct": 1, "links": [{"from": "openai", "to": "httpx"}],
            "packages": [{**graph_node("openai", 0), "distance": 1}]}


def test_depends_on_is_shown_first(served):
    html = drawn(page(package="pypi/httpx"))
    assert "idna" in html and "deep" in html and "openai" not in html
    assert "There are more levels below." not in html


def test_fewer_levels(served):
    app = page(package="pypi/httpx")
    app.session_state["levels"] = 1
    html = drawn(app.run())
    assert "idna" in html and ">deep<" not in html
    assert "There are more levels below." in html


def test_depended_on_by(served):
    app = page(package="pypi/httpx")
    app.session_state["direction"] = "Depended on by"
    html = drawn(app.run())
    assert "openai" in html and "1 stored packages depend on this, 1 directly." not in html
    assert "1 stored package depends on this, 1 directly." in html


@pytest.mark.parametrize("status,words", [
    ("not published", "Its dependencies are not known."),
    ("known", "It has no dependencies."),
])
def test_no_dependencies_is_not_unknown(served, monkeypatch, status, words):
    alone = graph_data(nodes=[graph_node("httpx", 0, dependencies=status)], links=[])
    monkeypatch.setattr(api_client, "graph", lambda e, n: api_client.Reply("ok", data=alone))
    assert words in drawn(page(package="pypi/httpx"))


def test_a_failing_graph_leaves_the_rest(served, monkeypatch):
    down = api_client.Reply("unavailable", message="The database cannot be reached.")
    monkeypatch.setattr(api_client, "graph", lambda e, n: down)
    html = drawn(page(package="pypi/httpx"))
    assert "The database cannot be reached." in html
    assert "Why this score" in html and "Maintainers" in html


def test_similar_cards_show_number_word_and_colour():
    found = [{"name": "flask", "size_mb": 0.5, "direct_dependency_count": 6, "risk_score": 41,
              "risk_label": "medium"}]
    html = package_parts.similar_row(found, "pypi", "web", None)
    assert "41" in html and ">MED<" in html and "severity-medium" in html
    assert 'href="?package=pypi%2Fflask&amp;q=web"' in html
    assert "No similar package found." in package_parts.similar_row([], "pypi", "", None)


@pytest.mark.parametrize("part,points,colour", [
    ("vulnerabilities", 5, "heavy"), ("depth", 4, "light"), ("maintainers", 10, "heavy")])
def test_bar_colour(part, points, colour):
    most = {"vulnerabilities": 35, "depth": 15, "maintainers": 20}[part]
    assert f'class="{colour}"' in package_parts.bar(reason(part, points, most, "x"))


@pytest.mark.parametrize("missing,words", [
    (1, "1 of these is not loaded, so its own dependencies are not shown."),
    (2, "2 of these are not loaded, so their own dependencies are not shown."),
])
def test_says_how_many_are_not_loaded(served, monkeypatch, missing, words):
    stubs = [graph_node(f"stub{i}", 1, dependencies="not loaded") for i in range(missing)]
    data = graph_data(nodes=[graph_node("httpx", 0), *stubs], links=[])
    monkeypatch.setattr(api_client, "graph", lambda e, n: api_client.Reply("ok", data=data))
    assert words in drawn(page(package="pypi/httpx"))


def test_no_note_when_all_are_loaded(served):
    assert "not loaded" not in drawn(page(package="pypi/httpx"))
