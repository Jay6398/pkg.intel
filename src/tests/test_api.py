from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from src.api import app as api
from src.db import session
from src.search.model import ModelError
from src.tests.fakes import FakeModel, store_package

SECRET = "hunter2"


def ask(engine, path, model_loader=FakeModel):
    app = api.create_app(engine, model_loader)
    # "with" runs the start-up step that loads the model.
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get(path)
    return response.status_code, response.json()


def test_answer_shape(engine):
    store_package(engine, "rich", (0, 0, 1))
    status, body = ask(engine, "/search?q=%20pretty%20output%20")
    assert status == 200
    assert body == {
        "query": "pretty output",
        "results": [{"ecosystem": "pypi", "name": "rich", "summary": "s", "size_mb": 1.5,
                     "direct_dependency_count": 0, "closeness": 1.0, "risk_score": None,
                     "risk_label": "not scored", "risk_reasons": [],
                     "last_release": "2026-01-01"}],
        "left_out": [], "unknown": [], "message": None,
    }


@pytest.mark.parametrize("path,words", [
    ("/search", "between 1 and 200 characters"),
    ("/search?q=%20%20", "between 1 and 200 characters"),
    ("/search?q=" + "a" * 201, "between 1 and 200 characters"),
    ("/search?q=a&limit=0", "from 1 to 50"),
    ("/search?q=a&limit=51", "from 1 to 50"),
    ("/search?q=a&limit=many", "from 1 to 50"),
    ("/search?q=a&ecosystem=rubygems", "must be pypi or npm"),
])
def test_refused_requests(engine, path, words):
    status, body = ask(engine, path)
    assert status == 422 and words in body["error"]


def test_nothing_prepared(engine):
    status, body = ask(engine, "/search?q=a")
    assert status == 503 and "prepare_search" in body["error"]


def test_model_that_cannot_be_loaded(engine):
    store_package(engine, "rich", (1, 0))

    def broken():
        raise ModelError("The search model could not be loaded.")

    status, body = ask(engine, "/search?q=a", broken)
    assert status == 503 and "search model" in body["error"]


def test_database_down():
    engine = session.make_engine(f"postgresql://user:{SECRET}@127.0.0.1:1/none")
    status, body = ask(engine, "/search?q=a")
    assert status == 503 and "database cannot be reached" in body["error"]
    assert SECRET not in str(body) and "127.0.0.1" not in str(body)


def test_missing_tables(test_engine):
    # An empty "schema" (a folder of tables) makes the tables invisible.
    engine = session.make_engine(test_engine.url.render_as_string(hide_password=False))
    engine = engine.execution_options(schema_translate_map={None: "no_such_schema"})
    status, body = ask(engine, "/search?q=a")
    assert status == 503 and "setup_database" in body["error"]
    with test_engine.connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar() == 1


def test_unexpected_error(engine, monkeypatch):
    def boom(*arguments):
        raise KeyError(SECRET)

    monkeypatch.setattr(api.search_engine, "search", boom)
    status, body = ask(engine, "/search?q=a")
    assert status == 500
    assert body == {"error": "Something went wrong."}


def test_ecosystem_setting(engine):
    store_package(engine, "rich", (0, 0, 1))
    store_package(engine, "chalk", (0, 0, 1), ecosystem="npm")
    status, body = ask(engine, "/search?q=colours&ecosystem=npm")
    assert status == 200 and [r["name"] for r in body["results"]] == ["chalk"]


@pytest.mark.parametrize("query", ["pretty%20output", "rich"])  # a description, then only a name
@pytest.mark.parametrize("stored,expected", [(date(2025, 3, 4), "2025-03-04"), (None, None)])
def test_last_release(engine, query, stored, expected):
    store_package(engine, "rich", (0, 0, 1), last_release=stored)
    status, body = ask(engine, f"/search?q={query}")
    assert status == 200 and body["results"][0]["last_release"] == expected
