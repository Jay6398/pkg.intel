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
        Package.risk_score, Package.risk_reasons,
    ).where(Package.ecosystem == ecosystem, Package.name == name)
    with Session(engine) as session:
        return session.execute(query).first()


def names(engine, ecosystem):
    """Every stored name in the ecosystem, stubs too."""
    query = select(Package.name).where(Package.ecosystem == ecosystem)
    with Session(engine) as session:
        return list(session.scalars(query))
