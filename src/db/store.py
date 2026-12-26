"""Saves packages and load runs. Never calls the internet."""
from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from src.db import models

JOB_NAME = "ingest"


def upsert_package(session, data):
    """Insert the package, or update it (also completes a stub). Returns its id."""
    values = {
        "latest_version": data.version,
        "summary": data.summary,
        "keywords": data.keywords,
        "size_mb": data.size_mb,
        "direct_dependency_count": None if data.dependencies is None else len(data.dependencies),
        "last_release": data.last_release,
        "is_deprecated": data.is_deprecated,
        "is_stub": False,
        "source": "curated",
        "updated_at": func.now(),
    }
    if data.weekly_downloads is not None:  # else the stored number stays
        values["weekly_downloads"] = data.weekly_downloads
    statement = insert(models.Package).values(ecosystem=data.ecosystem, name=data.name, **values)
    statement = statement.on_conflict_do_update(
        index_elements=["ecosystem", "name"], set_=values
    )
    return session.scalar(statement.returning(models.Package.id))


def stub_ids(session, ecosystem, names):
    """Ids of the named packages, first adding a stub for any that are not stored."""
    if not names:
        return {}
    rows = [{"ecosystem": ecosystem, "name": name} for name in names]
    session.execute(insert(models.Package).values(rows).on_conflict_do_nothing())
    query = select(models.Package.name, models.Package.id).where(
        models.Package.ecosystem == ecosystem, models.Package.name.in_(names)
    )
    return dict(session.execute(query).all())


def replace_dependencies(session, package_id, ecosystem, dependencies):
    session.execute(delete(models.PackageDependency).where(
        models.PackageDependency.package_id == package_id
    ))
    ids = stub_ids(session, ecosystem, sorted(dependencies))
    session.add_all(
        models.PackageDependency(
            package_id=package_id, depends_on_id=ids[name], version_range=version_range
        )
        for name, version_range in dependencies.items()
    )


def maintainer_id(session, ecosystem, username, is_organisation):
    values = {"username": username, "source": ecosystem, "is_organisation": is_organisation}
    session.execute(insert(models.Maintainer).values(**values).on_conflict_do_nothing())
    return session.scalar(select(models.Maintainer.id).filter_by(**values))


def replace_maintainers(session, package_id, ecosystem, people, organisation):
    session.execute(delete(models.PackageMaintainer).where(
        models.PackageMaintainer.package_id == package_id
    ))
    owners = [(name, False) for name in people]
    if organisation:
        owners.append((organisation, True))
    session.add_all(
        models.PackageMaintainer(
            package_id=package_id,
            maintainer_id=maintainer_id(session, ecosystem, name, is_organisation),
        )
        for name, is_organisation in owners
    )


def save_package(engine, data):
    """Save one package with its links, completely or not at all."""
    with Session(engine) as session, session.begin():  # commits at the end, else undoes
        package_id = upsert_package(session, data)
        replace_dependencies(session, package_id, data.ecosystem, data.dependencies or {})
        replace_maintainers(session, package_id, data.ecosystem, data.maintainers,
                            data.organisation)
        session.execute(
            insert(models.PackageUsage).values(package_id=package_id).on_conflict_do_nothing()
        )


def stored_release(engine, ecosystem, name):
    """(version, size) of a fully loaded package, or None."""
    query = select(models.Package.latest_version, models.Package.size_mb).where(
        models.Package.ecosystem == ecosystem,
        models.Package.name == name,
        models.Package.is_stub.is_(False),
    )
    with Session(engine) as session:
        row = session.execute(query).first()
    return tuple(row) if row else None


def recount_dependents(engine):
    """Set how many stored packages depend on each package."""
    link = models.PackageDependency
    count = (
        select(func.count())
        .where(link.depends_on_id == models.Package.id, link.package_id != models.Package.id)
        .scalar_subquery()
    )
    with engine.begin() as connection:
        connection.execute(update(models.Package).values(dependents_count=count))


def count_stubs(engine):
    with Session(engine) as session:
        return session.scalar(
            select(func.count()).select_from(models.Package).where(models.Package.is_stub)
        )


def start_run(engine, job_name=JOB_NAME):
    """Record that a job has started. Returns the run's id."""
    with Session(engine) as session, session.begin():
        run = models.IngestRun(job_name=job_name, status="running")
        session.add(run)
        session.flush()  # sends the row now, so it gets its id
        return run.id


def finish_run(engine, run_id, updated, status, new_vulnerabilities=0):
    with engine.begin() as connection:
        connection.execute(
            update(models.IngestRun)
            .where(models.IngestRun.id == run_id)
            .values(finished_at=func.now(), packages_updated=updated, status=status,
                    new_vulnerabilities=new_vulnerabilities)
        )
