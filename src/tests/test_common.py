import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

from src import common


@pytest.mark.parametrize("text", [
    "could not connect to postgresql://me:s3cret@localhost:5432/db",
    "bad url postgresql+psycopg://me:p@ss:s3cret@host/db",
    "connection failed: password=s3cret host=localhost",
])
def test_password_is_hidden(text):
    assert "s3cret" not in common.hide_passwords(text)


def test_database_error_names_the_server_only():
    engine = create_engine("postgresql+psycopg://me:s3cret@localhost:5432/db")
    error = OperationalError("connect", {}, Exception("password=s3cret refused\nmore"))
    message = common.describe_database_error(engine, error)
    assert "localhost:5432" in message
    assert "s3cret" not in message and "\n" not in message
