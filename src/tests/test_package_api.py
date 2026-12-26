from datetime import date

import pytest
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from src.db import models, session
from src.tests.fakes import store_links, store_package
from src.tests.test_api import ask


def set_risk(engine, name, score, reasons):
    with engine.begin() as connection:
        connection.execute(update(models.Package).where(models.Package.name == name)
                           .values(risk_score=score, risk_reasons=reasons))


def test_the_facts(engine):
    store_package(engine, "rich", version="2.0", summary="Pretty output", size_mb=1.5,
                  dependencies={"pygments": ""}, last_release=date(2026, 3, 4))
    status, body = ask(engine, "/packages/pypi/rich")
    assert status == 200
    assert body == {
        "ecosystem": "pypi", "name": "rich", "loaded": True, "version": "2.0",
        "summary": "Pretty output", "size_mb": 1.5, "direct_dependency_count": 1,
        "last_release": "2026-03-04", "risk_score": None, "risk_label": "not scored",
        "risk_reasons": [], "maintainers": [{"name": "ann", "organisation": False}],
        "vulnerabilities_checked": False, "vulnerabilities": [], "similar": [],
    }


def test_the_most_each_part_could_add(engine):
    store_package(engine, "rich")
    reasons = [{"part": "maintainers", "points": 10, "text": "2 maintainers"},
               {"part": "vulnerabilities", "points": None, "text": "Unknown"},
               {"part": "staleness", "points": 0, "text": "new"},
               {"part": "depth", "points": 0, "text": "none"},
               {"part": "deprecation", "points": 0, "text": "no"}]
    set_risk(engine, "rich", 15, reasons)
    _, body = ask(engine, "/packages/pypi/rich")
    # Without the 35 vulnerability points, the other 65 are scaled up to 100.
    assert [reason["max"] for reason in body["risk_reasons"]] == [31, None, 31, 23, 15]


@pytest.mark.parametrize("asked", ["Typing_Extensions", "typing.extensions"])
def test_the_naming_rules(engine, asked):
    store_package(engine, "typing-extensions")
    assert ask(engine, f"/packages/pypi/{asked}")[1]["name"] == "typing-extensions"


def test_a_scoped_name(engine):
    store_package(engine, "@babel/core", ecosystem="npm")
    status, body = ask(engine, "/packages/npm/@babel/core")
    assert status == 200 and body["name"] == "@babel/core"


def test_a_stub_is_not_loaded(engine):
    store_links(engine, {"app": ["lib"]})
    _, body = ask(engine, "/packages/pypi/lib")
    assert body["loaded"] is False
    assert body["summary"] is None and body["size_mb"] is None and body["risk_score"] is None


@pytest.mark.parametrize("path,status,words", [
    ("/packages/pypi/nothing", 404, "not tracked"),
    ("/packages/rubygems/rails", 422, "pypi or npm"),
])
def test_refused(engine, path, status, words):
    answer, body = ask(engine, path)
    assert answer == status and words in body["error"]


def test_database_that_cannot_be_reached():
    broken = session.make_engine("postgresql://nobody:hunter2@127.0.0.1:1/none")
    status, body = ask(broken, "/packages/pypi/rich")
    assert status == 503 and "hunter2" not in str(body)


def add_vulnerability(engine, name, osv_id, severity, fixed=None):
    with Session(engine) as db, db.begin():
        package_id = db.scalar(select(models.Package.id).where(models.Package.name == name))
        db.add(models.Vulnerability(package_id=package_id, osv_id=osv_id, severity=severity,
                                    fixed_version=fixed))


def checked(engine, name, version):
    with engine.begin() as connection:
        connection.execute(update(models.Package).where(models.Package.name == name)
                           .values(vulns_version=version))


def test_vulnerabilities_worst_first(engine):
    store_package(engine, "rich")
    checked(engine, "rich", "1.0")
    add_vulnerability(engine, "rich", "GHSA-low", "low", "1.1")
    add_vulnerability(engine, "rich", "GHSA-crit", "critical")
    _, body = ask(engine, "/packages/pypi/rich")
    assert body["vulnerabilities_checked"] is True
    assert body["vulnerabilities"] == [
        {"id": "GHSA-crit", "severity": "critical", "fixed_version": None},
        {"id": "GHSA-low", "severity": "low", "fixed_version": "1.1"}]


@pytest.mark.parametrize("asked_for", [None, "0.9"])  # never checked, or before the new release
def test_not_checked_sends_no_old_rows(engine, asked_for):
    store_package(engine, "rich")
    checked(engine, "rich", asked_for)
    add_vulnerability(engine, "rich", "GHSA-old", "high")
    _, body = ask(engine, "/packages/pypi/rich")
    assert body["vulnerabilities_checked"] is False and body["vulnerabilities"] == []


def test_maintainers_and_organisation(engine):
    store_package(engine, "rich", maintainers=["zed", "ann"], organisation="acme")
    _, body = ask(engine, "/packages/pypi/rich")
    assert body["maintainers"] == [
        {"name": "acme", "organisation": True},
        {"name": "ann", "organisation": False},
        {"name": "zed", "organisation": False}]


def test_similar(engine):
    store_package(engine, "rich", (1, 0))
    store_package(engine, "near", (1, 0.1))
    _, body = ask(engine, "/packages/pypi/rich")
    assert body["similar"] == [{"name": "near", "size_mb": 1.5, "direct_dependency_count": 0,
                                "risk_score": None, "risk_label": "not scored"}]
