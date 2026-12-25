"""Runs the Alembic migrations (the recorded steps that build the tables)."""
from alembic import command
from alembic.config import Config

from src import config


def upgrade(url):
    """Bring the database at `url` up to the newest tables."""
    settings = Config(str(config.ROOT_DIR / "alembic.ini"))
    settings.attributes["database_url"] = url  # read by migrations/env.py
    command.upgrade(settings, "head")
