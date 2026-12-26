"""Database reads for search, and saving embeddings. Never calls the internet."""
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from src.db import models

Package = models.Package
ECOSYSTEM = "pypi"  # search covers PyPI only so far
# A full package is one that has been fetched, not just named by a dependency.
FULL = (Package.ecosystem == ECOSYSTEM, Package.is_stub.is_(False))


def preparation_rows(engine):
    """What is needed to prepare each full package."""
    query = select(
        Package.id, Package.name, Package.summary, Package.keywords, Package.embedded_from
    ).where(*FULL).order_by(Package.name)
    with Session(engine) as session:
        return session.execute(query).all()


def save_embedding(engine, package_id, vector, embedded_from):
    with engine.begin() as connection:
        connection.execute(
            update(Package)
            .where(Package.id == package_id)
            .values(embedding=vector, embedded_from=embedded_from)
        )


def full_names(engine):
    with Session(engine) as session:
        return set(session.scalars(select(Package.name).where(*FULL)))


def prepared_count(engine):
    query = select(func.count()).select_from(Package).where(*FULL, Package.embedding.is_not(None))
    with Session(engine) as session:
        return session.scalar(query)


def details(engine, names):
    """The stored facts and embedding of each named package."""
    query = select(
        Package.name, Package.summary, Package.keywords, Package.size_mb,
        Package.direct_dependency_count, Package.embedding,
    ).where(*FULL, Package.name.in_(names)).order_by(Package.name)
    with Session(engine) as session:
        return session.execute(query).all()


def nearest(engine, vector, limit, exclude=()):
    """The closest prepared packages, best first, without the excluded names."""
    # "Cosine distance" compares directions: 0 means the same meaning. pgvector computes it.
    distance = Package.embedding.cosine_distance(vector)
    query = (
        select(
            Package.name, Package.summary, Package.size_mb, Package.direct_dependency_count,
            (1 - distance).label("closeness"),
        )
        .where(*FULL, Package.embedding.is_not(None), Package.name.not_in(list(exclude)))
        .order_by(distance, Package.name)
        .limit(limit)
    )
    with Session(engine) as session:
        return session.execute(query).all()
