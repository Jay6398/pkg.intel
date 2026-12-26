import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import func, inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.db import migrate, models

TABLES = {
    "package", "package_dependency", "maintainer", "package_maintainer", "package_usage",
    "ingest_run", "vulnerability", "fetch_job", "cleanup_run",
}


def package(name="rich", **values):
    return models.Package(ecosystem="pypi", name=name, **values)


def count(session, model):
    return session.scalar(select(func.count()).select_from(model))


def refused(engine, *rows):
    with pytest.raises(IntegrityError), Session(engine) as session, session.begin():
        session.add_all(rows)


def test_all_tables_exist(engine):
    assert TABLES <= set(inspect(engine).get_table_names())


def test_migration_matches_the_models(engine):
    with engine.connect() as connection:
        context = MigrationContext.configure(connection)
        assert compare_metadata(context, models.Base.metadata) == []


def test_new_package_has_safe_defaults(engine):
    with Session(engine) as session:
        row = package()
        session.add(row)
        session.commit()
        assert row.is_stub and row.is_active and not row.is_pinned and not row.is_deprecated
        assert row.dependents_count == 0 and row.source is None and row.added_at


def test_name_is_unique_per_ecosystem(engine):
    refused(engine, package(), package())
    with Session(engine) as session, session.begin():
        session.add_all([package(), models.Package(ecosystem="npm", name="rich")])


@pytest.mark.parametrize("values", [{"ecosystem": "cargo"}, {"source": "guessed"}])
def test_unknown_values_are_refused(engine, values):
    refused(engine, models.Package(**{"ecosystem": "pypi", "name": "x", **values}))


def test_one_advisory_can_affect_two_packages(engine):
    with Session(engine) as session, session.begin():
        first, second = package("a"), package("b")
        session.add_all([first, second])
        session.flush()
        for row in (first, second):
            session.add(models.Vulnerability(package_id=row.id, osv_id="GHSA-1"))


def test_deleting_a_package_removes_its_own_records(engine):
    with Session(engine) as session:
        main, needed = package("a"), package("b")
        person = models.Maintainer(username="ann", source="pypi")
        session.add_all([main, needed, person])
        session.flush()
        session.add_all([
            models.PackageDependency(package_id=main.id, depends_on_id=needed.id),
            models.PackageMaintainer(package_id=main.id, maintainer_id=person.id),
            models.PackageUsage(package_id=main.id),
            models.Vulnerability(package_id=main.id, osv_id="GHSA-1"),
            models.FetchJob(ecosystem="pypi", name="a", package_id=main.id, status="done"),
        ])
        session.commit()
        session.execute(text("DELETE FROM package WHERE name = 'a'"))
        session.commit()
        for gone in (models.PackageDependency, models.PackageMaintainer,
                     models.PackageUsage, models.Vulnerability):
            assert count(session, gone) == 0
        assert session.scalar(select(models.FetchJob.package_id)) is None
        assert count(session, models.Maintainer) == 1


def test_running_the_migration_again_changes_nothing(engine):
    with Session(engine) as session, session.begin():
        session.add(package())
    migrate.upgrade(engine.url.render_as_string(hide_password=False))
    with Session(engine) as session:
        assert count(session, models.Package) == 1


def test_risk_columns_hold_a_tree_and_reasons(engine):
    reasons = [{"part": "depth", "points": 5, "text": "12 packages in the tree, 2 levels"}]
    with Session(engine) as session:
        row = package(vulns_version="1.0", tree_version="1.0", tree_package_count=12,
                      tree_depth=2, risk_reasons=reasons)
        session.add(row)
        session.commit()
        session.refresh(row)
        assert row.risk_reasons == reasons and row.tree_depth == 2
