import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from src.db import models
from src.fetchers import http
from src.jobs import ingest
from src.tests.fakes import package

NAMES = [f"p{i}" for i in range(150)]


def fake_fetch(name, stats, known=None):
    if name == "p1":
        raise http.FetchError("not found")
    return package(name, dependencies={"shared": None})


def last_run(engine):
    with Session(engine) as session:
        return session.scalars(select(models.IngestRun).order_by(models.IngestRun.id.desc())).first()


def test_loads_reports_and_records(engine, capsys):
    assert ingest.run(engine, NAMES[:3], fake_fetch) == 0
    output = capsys.readouterr().out
    assert "[1/3] p0" in output and "loaded (1 dependencies)" in output
    assert "FAILED: not found" in output
    assert "Loaded: 2   Failed: 1   Stubs in database: 1" in output
    assert (last_run(engine).status, last_run(engine).packages_updated) == ("partial", 2)
    with Session(engine) as session:
        shared = session.scalar(select(models.Package).where(models.Package.name == "shared"))
        assert shared.dependents_count == 2


def test_nothing_loaded_is_a_failure(engine):
    assert ingest.run(engine, ["p1"], fake_fetch) == 1
    assert last_run(engine).status == "failed"


def list_file(tmp_path):
    path = tmp_path / "packages.csv"
    path.write_text("ecosystem,name,downloads\n" + "".join(f"pypi,{n},1\n" for n in NAMES),
                    encoding="utf-8")
    return path


@pytest.mark.parametrize("limit,count", [(None, 100), (3, 3), (500, 150)])
def test_limit(tmp_path, limit, count):
    assert ingest.read_list(list_file(tmp_path), limit) == NAMES[:count]


@pytest.mark.parametrize("limit", ["0", "-5"])
def test_limit_below_one_is_rejected(limit, capsys):
    assert ingest.main(["--limit", limit]) == 1
    assert "at least 1" in capsys.readouterr().out


def test_missing_list_file(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(ingest.config, "LIST_PATH", tmp_path / "none.csv")
    assert ingest.main([]) == 1
    assert "build_package_list" in capsys.readouterr().out


def test_stopped_database(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(ingest.config, "LIST_PATH", list_file(tmp_path))
    monkeypatch.setenv("DATABASE_URL", "postgresql://me:s3cret@localhost:1/db")
    assert ingest.main([]) == 1
    output = capsys.readouterr().out
    assert "localhost:1" in output and "Next step:" in output
    assert "s3cret" not in output and "Traceback" not in output


def test_missing_tables(engine, capsys):
    other = create_engine(engine.url, connect_args={"options": "-c search_path=nowhere"})
    assert ingest.run(other, ["p0"], fake_fetch) == 1
    assert "setup_database" in capsys.readouterr().out
    other.dispose()


def counts(engine):
    tables = (models.Package, models.PackageDependency, models.Maintainer,
              models.PackageMaintainer, models.PackageUsage)
    with Session(engine) as session:
        return [session.scalar(select(func.count()).select_from(t)) for t in tables]


def find(engine, name):
    with Session(engine) as session:
        return session.scalar(select(models.Package).where(models.Package.name == name))


def test_loading_twice_changes_no_counts(engine):
    ingest.run(engine, NAMES[2:5], fake_fetch)
    first = counts(engine)
    ingest.run(engine, NAMES[2:5], fake_fetch)
    assert counts(engine) == first


def test_a_failed_package_keeps_its_earlier_data(engine):
    ingest.run(engine, ["p1"], lambda name, stats, known: package(name, summary="old"))
    ingest.run(engine, ["p1"], fake_fetch)
    assert find(engine, "p1").summary == "old"


def test_known_version_and_size_are_passed_to_the_fetcher(engine, capsys):
    seen = []

    def fetch(name, stats, known):
        seen.append(known)
        return package(name, size_unchanged=known is not None)

    ingest.run(engine, ["a"], fetch)
    ingest.run(engine, ["a"], fetch)
    assert seen == [None, ("1.0", 1.5)]
    assert "size unchanged" in capsys.readouterr().out


def test_packages_beyond_the_limit_stay_curated(engine):
    ingest.run(engine, ["a", "b"], fake_fetch)
    ingest.run(engine, ["a"], fake_fetch)
    b = find(engine, "b")
    assert b.source == "curated" and not b.is_stub


def test_a_stopped_run_is_recorded_and_can_be_run_again(engine, capsys):
    def stopped(name, stats, known):
        if name == "b":
            raise KeyboardInterrupt
        return package(name, dependencies={"shared": None})

    assert ingest.run(engine, ["a", "b"], stopped) == 1
    run = last_run(engine)
    assert (run.status, run.packages_updated) == ("failed", 1) and run.finished_at
    assert find(engine, "shared").dependents_count == 1
    assert "Run the same command again" in capsys.readouterr().out
    assert ingest.run(engine, ["a", "b"], fake_fetch) == 0
    assert last_run(engine).status == "success"
