"""Database reads for search, and saving embeddings. Never calls the internet."""
from sqlalchemy import func, select, tuple_, update
from sqlalchemy.orm import Session

from src.db import models

Package = models.Package
# A full package is one that has been fetched, not just named by a dependency.
FULL = (Package.is_stub.is_(False),)
KEY = tuple_(Package.ecosystem, Package.name)  # what identifies a package


def preparation_rows(engine):
    """What is needed to prepare each full package."""
    query = select(
        Package.id, Package.ecosystem, Package.name, Package.summary, Package.keywords, Package.embedded_from
    ).where(*FULL).order_by(Package.ecosystem, Package.name)
    with Session(engine) as session:
        return session.execute(query).all()


def save_embedding(engine, package_id, vector, embedded_from):
    with engine.begin() as connection:
        connection.execute(
            update(Package)
            .where(Package.id == package_id)
            .values(embedding=vector, embedded_from=embedded_from)
        )


def full_packages(engine):
    """(ecosystem, name) of every full package."""
    query = select(Package.ecosystem, Package.name).where(*FULL)
    with Session(engine) as session:
        return [tuple(row) for row in session.execute(query)]


def prepared_count(engine):
    query = select(func.count()).select_from(Package).where(*FULL, Package.embedding.is_not(None))
    with Session(engine) as session:
        return session.scalar(query)


def details(engine, packages):
    """The stored facts and embedding of each (ecosystem, name)."""
    query = select(
        Package.ecosystem, Package.name, Package.summary, Package.keywords, Package.size_mb,
        Package.direct_dependency_count, Package.embedding, Package.risk_score,
        Package.risk_reasons, Package.last_release,
    ).where(*FULL, KEY.in_(packages)).order_by(Package.ecosystem, Package.name)
    with Session(engine) as session:
        return session.execute(query).all()


def nearest(engine, vector, limit, ecosystem=None, exclude=()):
    """The closest prepared packages, best first, without the excluded ones."""
    # "Cosine distance" compares directions: 0 means the same meaning. pgvector computes it.
    distance = Package.embedding.cosine_distance(vector)
    wanted = [*FULL, Package.embedding.is_not(None), KEY.not_in(list(exclude))]
    if ecosystem:
        wanted.append(Package.ecosystem == ecosystem)
    query = (
        select(
            Package.ecosystem, Package.name, Package.summary, Package.size_mb,
            Package.direct_dependency_count, Package.risk_score, Package.risk_reasons,
            Package.last_release, (1 - distance).label("closeness"),
        )
        .where(*wanted)
        .order_by(distance, Package.ecosystem, Package.name)
        .limit(limit)
    )
    with Session(engine) as session:
        return session.execute(query).all()
