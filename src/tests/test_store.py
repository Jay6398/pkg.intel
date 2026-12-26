import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.db import models, store
from src.tests.fakes import package


def rows(engine, query):
    with Session(engine) as session:
        return session.execute(query).all()


def find(engine, name):
    with Session(engine) as session:
        return session.scalar(select(models.Package).where(models.Package.name == name))


def links(engine):
    needed = models.Package.__table__.alias("needed")
    owner = models.Package.__table__.alias("owner")
    query = (
        select(owner.c.name, needed.c.name, models.PackageDependency.version_range)
        .join(owner, owner.c.id == models.PackageDependency.package_id)
        .join(needed, needed.c.id == models.PackageDependency.depends_on_id)
        .order_by(owner.c.name, needed.c.name)
    )
    return [tuple(row) for row in rows(engine, query)]


def test_saves_a_package_with_links_stubs_and_usage(engine):
    store.save_package(engine, package("rich", dependencies={"pygments": ">=2", "six": None},
                                       organisation="textual"))
    rich, stub = find(engine, "rich"), find(engine, "pygments")
    assert not rich.is_stub and rich.source == "curated" and rich.direct_dependency_count == 2
    assert rich.latest_version == "1.0" and rich.size_mb == 1.5 and rich.summary == "s"
    assert stub.is_stub and stub.source is None and stub.direct_dependency_count is None
    assert links(engine) == [("rich", "pygments", ">=2"), ("rich", "six", None)]
    people = rows(engine, select(models.Maintainer.username, models.Maintainer.is_organisation)
                  .order_by(models.Maintainer.username))
    assert [tuple(p) for p in people] == [("ann", False), ("textual", True)]
    assert rows(engine, select(models.PackageUsage.package_id, models.PackageUsage.view_count)) \
        == [(rich.id, 0)]


def test_a_stub_is_completed_and_keeps_its_links(engine):
    store.save_package(engine, package("rich", dependencies={"pygments": None}))
    stub_id = find(engine, "pygments").id
    store.save_package(engine, package("pygments"))
    full = find(engine, "pygments")
    assert full.id == stub_id and not full.is_stub and full.source == "curated"
    assert links(engine) == [("rich", "pygments", None)]


def test_self_and_circular_dependencies(engine):
    store.save_package(engine, package("a", dependencies={"a": None, "b": None}))
    store.save_package(engine, package("b", dependencies={"a": None}))
    store.recount_dependents(engine)
    assert len(links(engine)) == 3
    assert find(engine, "a").dependents_count == 1 and find(engine, "b").dependents_count == 1


def test_a_failure_saves_nothing(engine):
    with pytest.raises(Exception):
        store.save_package(engine, package("a", dependencies={"b": None}, maintainers=[None]))
    assert rows(engine, select(func.count()).select_from(models.Package)) == [(0,)]


def test_run_record(engine):
    run_id = store.start_run(engine)
    store.finish_run(engine, run_id, 7, "partial")
    with Session(engine) as session:
        run = session.get(models.IngestRun, run_id)
        assert (run.job_name, run.packages_updated, run.status) == ("ingest", 7, "partial")
        assert run.started_at and run.finished_at


def test_reloading_replaces_changed_links_without_duplicates(engine):
    store.save_package(engine, package("a", dependencies={"b": None, "c": None},
                                       maintainers=["ann", "bo"]))
    store.save_package(engine, package("a", dependencies={"c": ">=2", "d": None},
                                       maintainers=["bo"], version="2.0"))
    assert links(engine) == [("a", "c", ">=2"), ("a", "d", None)]
    assert find(engine, "a").latest_version == "2.0"
    people = select(func.count()).select_from(models.PackageMaintainer)
    assert rows(engine, people) == [(1,)]
    assert rows(engine, select(func.count()).select_from(models.Maintainer)) == [(2,)]


def test_stored_release(engine):
    assert store.stored_release(engine, "pypi", "a") is None
    store.save_package(engine, package("a", dependencies={"stub": None}))
    assert store.stored_release(engine, "pypi", "a") == ("1.0", 1.5)
    assert store.stored_release(engine, "pypi", "stub") is None


def test_keywords_are_saved_and_replaced(engine):
    store.save_package(engine, package(keywords=["terminal", "colour"]))
    assert find(engine, "rich").keywords == ["terminal", "colour"]
    store.save_package(engine, package(keywords=[]))
    assert find(engine, "rich").keywords == []


def test_the_same_name_in_two_ecosystems_is_two_packages(engine):
    store.save_package(engine, package("a", dependencies={"b": None}))
    store.save_package(engine, package("a", ecosystem="npm", dependencies={"b": None},
                                       version="9.0"))
    stored = rows(engine, select(models.Package.ecosystem, models.Package.name)
                  .order_by(models.Package.ecosystem, models.Package.name))
    assert [tuple(r) for r in stored] == [("npm", "a"), ("npm", "b"), ("pypi", "a"), ("pypi", "b")]
    link = models.PackageDependency
    owner, needed = models.Package.__table__.alias("o"), models.Package.__table__.alias("n")
    pairs = rows(engine, select(owner.c.ecosystem, needed.c.ecosystem)
                 .select_from(link)
                 .join(owner, owner.c.id == link.package_id)
                 .join(needed, needed.c.id == link.depends_on_id))
    assert sorted(tuple(p) for p in pairs) == [("npm", "npm"), ("pypi", "pypi")]
    people = rows(engine, select(models.Maintainer.source).order_by(models.Maintainer.source))
    assert [r.source for r in people] == ["npm", "pypi"]
    assert store.stored_release(engine, "npm", "a") == ("9.0", 1.5)


def test_missing_weekly_downloads_keep_the_stored_value(engine):
    store.save_package(engine, package("a", ecosystem="npm", weekly_downloads=50))
    store.save_package(engine, package("a", ecosystem="npm"))
    assert find(engine, "a").weekly_downloads == 50


def test_a_run_records_its_job_and_new_vulnerabilities(engine):
    run_id = store.start_run(engine, "refresh_risk")
    store.finish_run(engine, run_id, 3, "success", new_vulnerabilities=2)
    with Session(engine) as session:
        run = session.get(models.IngestRun, run_id)
        assert (run.job_name, run.new_vulnerabilities) == ("refresh_risk", 2)
