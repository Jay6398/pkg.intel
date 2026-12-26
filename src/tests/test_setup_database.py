from sqlalchemy.exc import OperationalError

from src.jobs import setup_database

ADDRESS = "postgresql://me:s3cret@localhost:5432/db"


def test_success_lists_the_tables(monkeypatch, capsys):
    monkeypatch.setenv("DATABASE_URL", ADDRESS)
    seen = []
    monkeypatch.setattr(setup_database.migrate, "upgrade", seen.append)
    assert setup_database.run() == 0
    assert seen == [ADDRESS]
    assert "package_dependency" in capsys.readouterr().out


def test_stopped_database_gives_a_plain_message(monkeypatch, capsys):
    monkeypatch.setenv("DATABASE_URL", ADDRESS)

    def stopped(url):
        raise OperationalError("connect", {}, Exception("password=s3cret refused"))

    monkeypatch.setattr(setup_database.migrate, "upgrade", stopped)
    assert setup_database.run() == 1
    output = capsys.readouterr().out
    assert "Problem:" in output and "localhost:5432" in output and "Next step:" in output
    assert "s3cret" not in output and "Traceback" not in output


def test_missing_address(monkeypatch, capsys):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert setup_database.run() == 1
    assert "DATABASE_URL" in capsys.readouterr().out
