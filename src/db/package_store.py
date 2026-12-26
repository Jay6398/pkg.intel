"""Database reads for the package page. Never calls the internet and never writes."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db import models

Package = models.Package


def get_package(engine, ecosystem, name):
    """The stored facts of one package, or None."""
    query = select(
        Package.id, Package.ecosystem, Package.name, Package.latest_version, Package.summary,
        Package.size_mb, Package.direct_dependency_count, Package.last_release, Package.is_stub,
        Package.risk_score, Package.risk_reasons, Package.vulns_version, Package.embedding,
    ).where(Package.ecosystem == ecosystem, Package.name == name)
    with Session(engine) as session:
        return session.execute(query).first()


def names(engine, ecosystem):
    """Every stored name in the ecosystem, stubs too."""
    query = select(Package.name).where(Package.ecosystem == ecosystem)
    with Session(engine) as session:
        return list(session.scalars(query))


def maintainers(engine, package_id):
    """(username, is_organisation), organisations first."""
    person, link = models.Maintainer, models.PackageMaintainer
    query = (select(person.username, person.is_organisation)
             .join(link, link.maintainer_id == person.id)
             .where(link.package_id == package_id)
             .order_by(person.is_organisation.desc(), person.username))
    with Session(engine) as session:
        return session.execute(query).all()


def vulnerabilities(engine, package_id):
    found = models.Vulnerability
    query = (select(found.osv_id, found.severity, found.fixed_version)
             .where(found.package_id == package_id).order_by(found.osv_id))
    with Session(engine) as session:
        return session.execute(query).all()
