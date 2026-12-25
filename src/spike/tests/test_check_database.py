import pytest
from sqlalchemy.exc import OperationalError

from src.spike import check_database, common, embeddings

SAVED = [{"ecosystem": "pypi", "name": "a", "summary": "s"}]


@pytest.mark.parametrize("stored,saved,found,seconds,passed", [
    (40, 40, 5, 0.01, True),
    (39, 39, 5, 0.01, True),
    (39, 40, 5, 0.01, False),
    (40, 40, 4, 0.01, False),
    (40, 40, 5, 1.0, False),
])
def test_pass_rule(stored, saved, found, seconds, passed):
    assert check_database.judge(stored, saved, found, seconds).passed is passed


def test_warns_when_fewer_than_forty_packages_were_saved():
    assert "39" in check_database.judge(39, 39, 5, 0.01).warnings[0]


@pytest.mark.parametrize("start", ["postgresql://", "postgres://"])
def test_start_of_the_address_is_changed_for_the_driver(start):
    changed = common.to_psycopg_url(start + "u:p@localhost:5432/db")
    assert changed == "postgresql+psycopg://u:p@localhost:5432/db"


@pytest.fixture
def saved_data(tmp_path, monkeypatch):
    path = tmp_path / "packages.json"
    common.save_data({"packages": SAVED, "failures": []}, path)
    monkeypatch.setattr(embeddings, "load_model", lambda: None)
    monkeypatch.setattr(embeddings, "embed", lambda model, texts: [[0.0] * 384 for _ in texts])
    return path


def test_missing_address_gives_clear_instructions(saved_data, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    result = check_database.run(saved_data)
    assert not result.passed
    assert "DATABASE_URL" in result.problem and ".env" in result.problem and result.fallback


def test_unreachable_database_never_shows_the_password(saved_data, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://me:s3cret@localhost:5432/db")

    def stopped(*args):
        raise OperationalError("connect", {}, Exception("password=s3cret refused"))

    monkeypatch.setattr(check_database, "store_and_search", stopped)
    result = check_database.run(saved_data)
    text = common.format_result(result)
    assert not result.passed and "localhost:5432" in result.problem
    assert "s3cret" not in text and result.fallback


def test_unreadable_address_fails_plainly(saved_data, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "nonsense s3cret")
    result = check_database.run(saved_data)
    assert not result.passed and "s3cret" not in common.format_result(result)
