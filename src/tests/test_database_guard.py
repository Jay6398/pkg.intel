import pytest
from sqlalchemy import inspect

from src.db import migrate
from src.tests.database_guard import UnsafeDatabaseError, check_test_url


@pytest.mark.parametrize("url", [
    None,
    "",
    "nonsense",
    "postgresql://u:s3cret@localhost:5432/package_intel",
    "postgresql://u:s3cret@localhost:5432/x_test?dbname=package_intel",
])
def test_unsafe_addresses_are_refused_with_instructions(url):
    with pytest.raises(UnsafeDatabaseError, match="_test") as caught:
        check_test_url(url)
    assert "s3cret" not in str(caught.value)


def test_a_test_database_is_accepted():
    url = "postgresql://u:p@localhost:5432/package_intel_test"
    assert check_test_url(url) == url


def test_migrations_go_to_the_address_passed_in(engine, monkeypatch):
    # If DATABASE_URL were used, this would fail: nothing listens on port 1.
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@localhost:1/wrong")
    migrate.upgrade(engine.url.render_as_string(hide_password=False))
    assert "package" in inspect(engine).get_table_names()
