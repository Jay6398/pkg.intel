from sqlalchemy import func, select, update

from src.db import models
from src.tests.fakes import store_links
from src.tests.test_api import ask


def row_counts(engine):
    tables = (models.Package, models.PackageDependency, models.PackageUsage)
    with engine.connect() as connection:
        return [connection.scalar(select(func.count()).select_from(table)) for table in tables]


def test_graph(engine):
    store_links(engine, {"app": ["lib", "blind"], "lib": ["deep"], "deep": ["deeper"],
                         "deeper": ["deepest"], "blind": None})
    before = row_counts(engine)
    status, body = ask(engine, "/graph/pypi/app")
    assert status == 200
    assert (body["ecosystem"], body["root"], body["max_levels"]) == ("pypi", "app", 3)
    assert body["truncated"] is True
    assert [(n["name"], n["level"], n["dependencies"]) for n in body["nodes"]] == [
        ("app", 0, "known"), ("blind", 1, "not published"), ("lib", 1, "known"),
        ("deep", 2, "known"), ("deeper", 3, "known"),
    ]
    assert body["nodes"][0] == {
        "name": "app", "version": "1.0", "level": 0, "dependencies": "known",
        "risk_score": None, "risk_label": "not scored", "risk_reasons": [],
    }
    assert body["links"] == [
        {"from": "app", "to": "blind"}, {"from": "app", "to": "lib"},
        {"from": "deep", "to": "deeper"}, {"from": "lib", "to": "deep"},
    ]
    assert row_counts(engine) == before


def test_scoped_name_and_stub(engine):
    store_links(engine, {"@scope/app": ["@types/node"]}, ecosystem="npm")
    status, body = ask(engine, "/graph/npm/@scope/app")
    assert status == 200 and body["root"] == "@scope/app" and body["truncated"] is False
    assert body["nodes"][1]["name"] == "@types/node"
    assert body["nodes"][1]["dependencies"] == "not loaded"
    assert body["nodes"][1]["version"] is None


def test_graph_refusals(engine):
    assert ask(engine, "/graph/pypi/nothing") == (404, {"error": "This package is not tracked."})
    status, body = ask(engine, "/graph/rubygems/rails")
    assert status == 422 and body == {"error": "The ecosystem must be pypi or npm."}


def test_blast_radius_of_a_stub(engine):
    # "bottom" is never stored in full. a and b need it, and top needs both.
    store_links(engine, {"top": ["b", "a"], "a": ["bottom"], "b": ["bottom"]})
    with engine.begin() as connection:
        connection.execute(update(models.Package).where(models.Package.name == "a")
                           .values(risk_score=40))
    before = row_counts(engine)
    status, body = ask(engine, "/blast-radius/pypi/bottom")
    assert status == 200
    assert body["package"] == {
        "name": "bottom", "version": None, "dependencies": "not loaded",
        "risk_score": None, "risk_label": "not scored", "risk_reasons": [],
    }
    assert (body["total"], body["direct"]) == (3, 2)
    assert [(p["name"], p["distance"], p["risk_score"]) for p in body["packages"]] == [
        ("a", 1, 40), ("b", 1, None), ("top", 2, None)]
    assert body["note"] == "Counts only the packages stored in this app."
    assert row_counts(engine) == before
    with engine.connect() as connection:
        scores = connection.scalars(select(models.Package.risk_score)
                                    .where(models.Package.risk_score.is_not(None))).all()
    assert scores == [40]


def test_blast_radius_of_a_scoped_name_nothing_needs(engine):
    store_links(engine, {"@types/node": []}, ecosystem="npm")
    status, body = ask(engine, "/blast-radius/npm/@types/node")
    assert status == 200 and (body["total"], body["direct"], body["packages"]) == (0, 0, [])


def test_blast_radius_refusals(engine):
    assert ask(engine, "/blast-radius/pypi/nothing") == (
        404, {"error": "This package is not tracked."})
    status, body = ask(engine, "/blast-radius/rubygems/rails")
    assert status == 422 and body == {"error": "The ecosystem must be pypi or npm."}
