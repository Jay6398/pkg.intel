"""Stops the tests from ever emptying a database that is not a test database."""
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

SETUP_HELP = (
    "Set TEST_DATABASE_URL in .env to a database whose name ends in _test "
    "(specs/002-data-foundation/quickstart.md step 2)."
)


class UnsafeDatabaseError(Exception):
    """The test database address is missing or not safe to empty."""


def check_test_url(url):
    """Return the address if it is safe to empty, otherwise explain why not."""
    if not url:
        raise UnsafeDatabaseError(f"TEST_DATABASE_URL is not set. {SETUP_HELP}")
    try:
        parsed = make_url(url)
    except (ArgumentError, ValueError):
        raise UnsafeDatabaseError(f"TEST_DATABASE_URL is not a valid address. {SETUP_HELP}") from None
    # "?dbname=" would override the name in the path, so it is not allowed.
    if "dbname" in parsed.query or not (parsed.database or "").endswith("_test"):
        raise UnsafeDatabaseError(f"Refusing to use this database for tests. {SETUP_HELP}")
    return url
