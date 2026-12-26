"""The tables, written as Python classes (section 8 of the project document).

SQLAlchemy turns each class into a table and each `mapped_column` into a column.
`Mapped[str]` is a required value, `Mapped[str | None]` may be empty.
"""
from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    CheckConstraint, DateTime, ForeignKey, MetaData, String, UniqueConstraint, false, func, text,
    true,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

VECTOR_LENGTH = 384  # numbers per embedding from the search model


class Base(DeclarativeBase):
    # Gives every rule in the database a predictable name, so migrations can change it.
    metadata = MetaData(naming_convention={
        "pk": "pk_%(table_name)s",
        "ix": "ix_%(table_name)s_%(column_0_name)s",
        "uq": "uq_%(table_name)s_%(column_0_N_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
    })
    type_annotation_map = {datetime: DateTime(timezone=True)}


def package_key(**options):
    """A column pointing at a package. Its row is deleted with the package."""
    return mapped_column(ForeignKey("package.id", ondelete="CASCADE"), **options)


def now_column():
    return mapped_column(server_default=func.now())


class Package(Base):
    __tablename__ = "package"
    __table_args__ = (
        UniqueConstraint("ecosystem", "name"),
        CheckConstraint("ecosystem IN ('pypi', 'npm')", name="ecosystem"),
        CheckConstraint("source IN ('curated', 'on_demand')", name="source"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    ecosystem: Mapped[str]
    name: Mapped[str]
    latest_version: Mapped[str | None]
    summary: Mapped[str | None]
    embedding = mapped_column(Vector(VECTOR_LENGTH), nullable=True)
    keywords = mapped_column(ARRAY(String), nullable=True)  # ARRAY is a list in one column
    embedded_from: Mapped[str | None]  # model name and text the embedding was made from
    size_mb: Mapped[float | None]
    direct_dependency_count: Mapped[int | None]
    dependents_count: Mapped[int] = mapped_column(server_default=text("0"))
    weekly_downloads: Mapped[int | None]
    last_release: Mapped[date | None]
    is_deprecated: Mapped[bool] = mapped_column(server_default=false())
    is_active: Mapped[bool] = mapped_column(server_default=true())
    is_stub: Mapped[bool] = mapped_column(server_default=true())  # name only, not fetched yet
    source: Mapped[str | None]  # empty while the package is a stub
    is_pinned: Mapped[bool] = mapped_column(server_default=false())
    added_at: Mapped[datetime] = now_column()
    risk_score: Mapped[float | None]
    risk_reasons = mapped_column(JSONB, nullable=True)  # JSONB holds a list inside one column
    # The version each answer was asked for. After a new release the old answer no longer counts.
    vulns_version: Mapped[str | None]
    tree_version: Mapped[str | None]
    tree_package_count: Mapped[int | None]  # every package pulled in, direct or not
    tree_depth: Mapped[int | None]  # levels; direct dependencies are level 1
    updated_at: Mapped[datetime] = now_column()


class PackageDependency(Base):
    __tablename__ = "package_dependency"
    __table_args__ = (UniqueConstraint("package_id", "depends_on_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    package_id: Mapped[int] = package_key()  # the package that needs the other one
    depends_on_id: Mapped[int] = package_key(index=True)
    version_range: Mapped[str | None]
    is_dev_only: Mapped[bool] = mapped_column(server_default=false())


class Maintainer(Base):
    __tablename__ = "maintainer"
    __table_args__ = (UniqueConstraint("source", "username", "is_organisation"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str]
    source: Mapped[str]
    is_organisation: Mapped[bool] = mapped_column(server_default=false())


class PackageMaintainer(Base):
    __tablename__ = "package_maintainer"

    package_id: Mapped[int] = package_key(primary_key=True)
    maintainer_id: Mapped[int] = mapped_column(
        ForeignKey("maintainer.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class PackageUsage(Base):
    __tablename__ = "package_usage"

    package_id: Mapped[int] = package_key(primary_key=True)
    view_count: Mapped[int] = mapped_column(server_default=text("0"))
    search_hit_count: Mapped[int] = mapped_column(server_default=text("0"))
    last_accessed_at: Mapped[datetime | None]
    first_added_at: Mapped[datetime] = now_column()


class IngestRun(Base):
    __tablename__ = "ingest_run"
    __table_args__ = (
        CheckConstraint("status IN ('running', 'success', 'partial', 'failed')", name="status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    job_name: Mapped[str]
    started_at: Mapped[datetime] = now_column()
    finished_at: Mapped[datetime | None]
    packages_updated: Mapped[int] = mapped_column(server_default=text("0"))
    new_vulnerabilities: Mapped[int] = mapped_column(server_default=text("0"))
    status: Mapped[str]


# The tables below are filled by later features.

class Vulnerability(Base):
    __tablename__ = "vulnerability"
    # Unique per package: one advisory can affect several packages.
    __table_args__ = (UniqueConstraint("package_id", "osv_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    package_id: Mapped[int] = package_key()
    osv_id: Mapped[str]
    severity: Mapped[str | None]
    affected_versions: Mapped[str | None]
    fixed_version: Mapped[str | None]
    published: Mapped[date | None]


class FetchJob(Base):
    __tablename__ = "fetch_job"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'done', 'failed')", name="status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    ecosystem: Mapped[str]
    name: Mapped[str]
    package_id: Mapped[int | None] = mapped_column(
        ForeignKey("package.id", ondelete="SET NULL")
    )
    status: Mapped[str]
    error_message: Mapped[str | None]
    requested_by: Mapped[str | None]
    requested_at: Mapped[datetime] = now_column()
    finished_at: Mapped[datetime | None]


class CleanupRun(Base):
    __tablename__ = "cleanup_run"

    id: Mapped[int] = mapped_column(primary_key=True)
    started_at: Mapped[datetime] = now_column()
    finished_at: Mapped[datetime | None]
    dry_run: Mapped[bool] = mapped_column(server_default=true())
    packages_deleted: Mapped[int] = mapped_column(server_default=text("0"))
    db_size_before_mb: Mapped[float | None]
    db_size_after_mb: Mapped[float | None]
    status: Mapped[str | None]
