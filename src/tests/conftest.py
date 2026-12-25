"""Shared fixtures. A "fixture" is a setup step that a test asks for by naming it."""
import os

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from src import common
from src.db import migrate, models, session
from src.tests.database_guard import SETUP_HELP, check_test_url


@pytest.fixture(scope="session")
def test_engine():
    """The migrated test database. Built once, only if some test asks for it."""
    common.load_settings()
    url = check_test_url(os.environ.get("TEST_DATABASE_URL"))
    engine = session.make_engine(url)
    try:
        migrate.upgrade(url)
    except OperationalError as error:
        pytest.fail(f"{common.describe_database_error(engine, error)} {SETUP_HELP}", pytrace=False)
    yield engine
    engine.dispose()


@pytest.fixture
def engine(test_engine):
    """The test database with every table empty."""
    names = ", ".join(table.name for table in models.Base.metadata.sorted_tables)
    with test_engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
    return test_engine
