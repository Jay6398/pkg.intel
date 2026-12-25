import pytest

from src.db import session


def test_reads_the_address_from_the_environment(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@localhost:5432/db")
    engine = session.make_engine()
    assert engine.url.drivername == "postgresql+psycopg" and engine.url.database == "db"


def test_missing_address_says_what_to_do(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(session.DatabaseSettingError, match=r"DATABASE_URL.*\.env"):
        session.make_engine()


def test_unreadable_address_does_not_repeat_it():
    with pytest.raises(session.DatabaseSettingError) as caught:
        session.make_engine("nonsense s3cret")
    assert "s3cret" not in str(caught.value)
