"""Connecting to the database."""
import os
import re

from sqlalchemy import create_engine


class DatabaseSettingError(ValueError):
    """The database address is missing or unreadable."""


def to_psycopg_url(url):
    """Tell SQLAlchemy to use the psycopg driver, so .env can keep the standard form."""
    return re.sub(r"^postgres(ql)?://", "postgresql+psycopg://", url)


def make_engine(url=None):
    """An "engine" is SQLAlchemy's handle on a database. It connects when first used."""
    url = url or os.environ.get("DATABASE_URL")
    if not url:
        raise DatabaseSettingError("DATABASE_URL is not set. Add it to the .env file.")
    try:
        return create_engine(to_psycopg_url(url), connect_args={"connect_timeout": 5})
    except Exception:
        # "from None" drops the original message, which could contain the password.
        raise DatabaseSettingError("DATABASE_URL is not a valid database address.") from None
