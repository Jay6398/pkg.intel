"""Drives the page without a browser. Streamlit's AppTest runs the script and lists what it drew."""
import pytest
from streamlit.testing.v1 import AppTest

from src import config
from src.tests.test_ui_components import result
from src.ui import api_client

PAGE = str(config.ROOT_DIR / "src" / "ui" / "app.py")


@pytest.fixture
def asked(monkeypatch):
    """A pretend API. Returns the list of searches made."""
    calls = []

    def search(query, ecosystem):
        calls.append((query, ecosystem))
        note = "Left out requests because you asked for an alternative to it."
        return api_client.Reply("ok", data={
            "results": [result()], "message": note if "alternative" in query else None})

    monkeypatch.setattr(api_client, "search", search)
    monkeypatch.setattr(api_client, "status", lambda: None, raising=False)
    return calls


def page(**address):
    app = AppTest.from_file(PAGE, default_timeout=30)
    for key, value in address.items():
        app.query_params[key] = value
    return app.run()


def drawn(app):
    """All the HTML on the page, without the style sheet."""
    bodies = [element.proto.body for element in app.get("html")]
    return "".join(body for body in bodies if not body.startswith("<style>"))


def search(app, query):
    app.text_input(key="query").input(query)
    return app.button[0].click().run()


def test_nothing_is_searched_before_a_query(asked):
    app = page()
    assert not app.exception and asked == []
    assert "httpx" not in drawn(app)


def test_searching_shows_cards_and_keeps_the_query_in_the_address(asked):
    app = search(page(), "  http client ")
    assert asked == [("http client", None)]
    assert "httpx" in drawn(app) and "1 match" in drawn(app)
    assert app.query_params["q"] == "http client"


def test_choosing_an_ecosystem_searches_at_once_with_the_submitted_query(asked):
    app = search(page(), "http client")
    app.text_input(key="query").input("typed but not submitted")
    app.session_state["ecosystem"] = "npm"
    app.run()
    assert asked[-1] == ("http client", "npm")
    assert app.query_params["ecosystem"] == "npm"


def test_an_address_with_a_query_searches_at_once(asked):
    app = page(q="http client", ecosystem="pypi")
    assert asked == [("http client", "pypi")]
    assert app.text_input(key="query").value == "http client"
    assert app.session_state["ecosystem"] == "PyPI"


def test_an_unknown_ecosystem_in_the_address_means_all(asked):
    app = page(q="http", ecosystem="rubygems")
    assert asked == [("http", None)] and app.session_state["ecosystem"] == "All"


def test_the_answer_is_kept_but_search_asks_again(asked):
    app = search(page(), "http")
    app.run()
    assert len(asked) == 1
    search(app, "http")
    assert len(asked) == 2


def test_the_explanation_is_shown(asked):
    assert "Left out requests" in drawn(search(page(), "alternative to requests"))


def answer_with(monkeypatch, *replies):
    """Make the pretend API give these replies, one per search."""
    waiting, calls = list(replies), []

    def fake(query, ecosystem):
        calls.append(query)
        return waiting.pop(0)

    monkeypatch.setattr(api_client, "search", fake)
    return calls


def ok(results, note=None):
    return api_client.Reply("ok", data={"results": results, "message": note})


def test_no_good_match(asked, monkeypatch):
    answer_with(monkeypatch, ok([], "No stored package matches this well."))
    html = drawn(search(page(), "bake a cake"))
    assert "No stored package matches this well." in html and 'class="card"' not in html


@pytest.mark.parametrize("state,words", [
    ("refused", "The query must be between 1 and 200 characters."),
    ("unavailable", api_client.UNAVAILABLE),
])
def test_a_failed_search_explains_and_is_not_kept(asked, monkeypatch, state, words):
    reply = api_client.Reply(state, message=words)
    calls = answer_with(monkeypatch, reply, reply)
    app = search(page(), "http")
    assert words in drawn(app) and app.text_input(key="query").value == "http"
    app.run()
    assert len(calls) == 2


def test_an_empty_box_shows_the_rule(asked, monkeypatch):
    rule = "The query must be between 1 and 200 characters."
    calls = answer_with(monkeypatch, api_client.Reply("refused", message=rule))
    app = page()
    assert rule not in drawn(app)
    search(app, "   ")
    assert calls == [""] and rule in drawn(app) and "q" not in app.query_params


def test_a_second_search_replaces_the_first(asked, monkeypatch):
    answer_with(monkeypatch, ok([result()], "First note."), ok([result(name="flask")]))
    app = search(page(), "http")
    html = drawn(search(app, "web"))
    assert "flask" in html and "First note." not in html and ">httpx<" not in html


@pytest.mark.parametrize("updated,words", [
    ("2026-12-26", "synced 26 Dec 2026"), (None, "last update unknown")])
def test_the_header_shows_the_data_date(asked, monkeypatch, updated, words):
    monkeypatch.setattr(api_client, "status", lambda: updated)
    assert words in drawn(page())


def test_the_first_visit_is_dark(asked):
    assert 'data-theme="dark"' in drawn(page())


def test_switching_theme_keeps_the_query_and_results(asked):
    app = search(page(), "http")
    app.session_state["theme"] = "light"
    app.run()
    html = drawn(app)
    assert 'data-theme="light"' in html and "httpx" in html
    assert app.text_input(key="query").value == "http"
    assert len(asked) == 1
