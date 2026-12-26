"""Database reads for the dependency graph. Never calls the internet and never writes."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db import models

Package = models.Package
Link = models.PackageDependency


def read_graph(engine, ecosystem):
    """(package rows, [(package id, id it needs), ...]) for one ecosystem."""
    packages = select(
        Package.id, Package.name, Package.latest_version, Package.is_stub,
        Package.direct_dependency_count, Package.risk_score, Package.risk_reasons,
    ).where(Package.ecosystem == ecosystem).order_by(Package.name)
    # Links never cross ecosystems, so checking one end is enough.
    links = select(Link.package_id, Link.depends_on_id).join(
        Package, Package.id == Link.package_id
    ).where(Package.ecosystem == ecosystem, Link.is_dev_only.is_(False))
    with Session(engine) as session:
        return session.execute(packages).all(), [tuple(row) for row in session.execute(links)]
