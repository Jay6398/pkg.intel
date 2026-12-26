"""Alembic runs this file to connect before applying the migrations."""
import os

from alembic import context

from src import common
from src.db import models, session


def database_url():
    """The address passed in by the caller. DATABASE_URL only when none was passed."""
    url = context.config.attributes.get("database_url")
    if url:
        return url
    common.load_settings()
    return os.environ.get("DATABASE_URL")


def run_migrations():
    engine = session.make_engine(database_url())
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=models.Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run_migrations()
