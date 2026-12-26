"""Database reads and writes for vulnerabilities and risk. Never calls the internet."""
from dataclasses import asdict

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from src.db import models
from src.risk.score import Facts

Package = models.Package
# A package can be checked once it has been fetched and has a version.
CHECKABLE = (Package.is_stub.is_(False), Package.latest_version.is_not(None))
ORDER = (Package.ecosystem, Package.name)


def checkable_packages(engine):
    """What the checks need to know about each fully loaded package."""
    query = select(
        Package.id, Package.ecosystem, Package.name, Package.latest_version,
        Package.tree_version,
    ).where(*CHECKABLE).order_by(*ORDER)
    with Session(engine) as session:
        return session.execute(query).all()


def replace_vulnerabilities(engine, package_id, version, found):
    """Store what is open for this version. Returns how many were not stored before."""
    table = models.Vulnerability
    with Session(engine) as session, session.begin():  # all of it, or nothing
        before = set(session.scalars(
            select(table.osv_id).where(table.package_id == package_id)))
        session.execute(delete(table).where(table.package_id == package_id))
        session.add_all(table(package_id=package_id, **asdict(item)) for item in found)
        session.execute(
            update(Package).where(Package.id == package_id).values(vulns_version=version))
    return len({item.osv_id for item in found} - before)


def unpublished_dependencies(engine):
    """(ecosystem, name) of loaded packages whose dependency list is unknown."""
    query = select(*ORDER).where(
        Package.is_stub.is_(False), Package.direct_dependency_count.is_(None)
    ).order_by(*ORDER)
    with Session(engine) as session:
        return [tuple(row) for row in session.execute(query)]


def save_tree(engine, package_id, version, package_count, levels):
    with engine.begin() as connection:
        connection.execute(update(Package).where(Package.id == package_id).values(
            tree_version=version, tree_package_count=package_count, tree_depth=levels))


def open_severities(session):
    """{package id: [severity, ...]}"""
    table = models.Vulnerability
    found = {}
    for package_id, severity in session.execute(select(table.package_id, table.severity)):
        found.setdefault(package_id, []).append(severity)
    return found


def owners(session):
    """{package id: (number of people, owned by an organisation)}"""
    link, person = models.PackageMaintainer, models.Maintainer
    query = select(link.package_id, person.is_organisation).join(
        person, person.id == link.maintainer_id)
    found = {}
    for package_id, is_organisation in session.execute(query):
        people, organisation = found.get(package_id, (0, False))
        found[package_id] = (people + (not is_organisation), organisation or is_organisation)
    return found


def facts_for(package, severities, owner):
    """What the scorer may use.

    Vulnerabilities of another version count as unchecked. A tree of an earlier version is
    used, and named in the reason, because a tree changes little from release to release.
    """
    checked = package.vulns_version == package.latest_version
    # Without the package's own dependency list, an empty tree would look safe.
    tree_known = (package.tree_version is not None
                  and package.direct_dependency_count is not None)
    earlier = tree_known and package.tree_version != package.latest_version
    return Facts(
        severities=severities if checked else None,
        maintainers=owner[0],
        organisation=owner[1],
        last_release=package.last_release,
        package_count=package.tree_package_count if tree_known else None,
        levels=package.tree_depth if tree_known else None,
        deprecated=package.is_deprecated,
        tree_from=package.tree_version if earlier else None,
    )


def scoring_facts(engine):
    """(package id, Facts) for every fully loaded package."""
    with Session(engine) as session:
        severities, people = open_severities(session), owners(session)
        packages = session.scalars(
            select(Package).where(Package.is_stub.is_(False)).order_by(*ORDER))
        return [
            (p.id, facts_for(p, severities.get(p.id, []), people.get(p.id, (0, False))))
            for p in packages
        ]


def save_score(engine, package_id, total, reasons):
    with engine.begin() as connection:
        connection.execute(update(Package).where(Package.id == package_id).values(
            risk_score=total, risk_reasons=reasons))
