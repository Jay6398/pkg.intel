import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from src.db import models
from src.fetchers import http
from src.jobs import ingest
from src.tests.fakes import package

NAMES = [f"p{i}" for i in range(150)]


def pypi(*names):
    return [("pypi", name) for name in names]


def load(engine, names, fetch):
    """Load PyPI names with a stand-in fetcher."""
    return ingest.run(engine, pypi(*names), {"pypi": fetch})


def fake_fetch(name, stats, known=None):
    if name == "p1":
        raise http.FetchError("not found")
    return package(name, dependencies={"shared": None})


def last_run(engine):
    with Session(engine) as session:
        return session.scalars(select(models.IngestRun).order_by(models.IngestRun.id.desc())).first()


def test_loads_reports_and_records(engine, capsys):
    assert load(engine, NAMES[:3], fake_fetch) == 0
    output = capsys.readouterr().out
    assert "[1/3] pypi p0" in output and "loaded (1 dependencies)" in output
    assert "FAILED: not found" in output
    assert "Loaded: 2   Failed: 1   Stubs in database: 1" in output
    assert (last_run(engine).status, last_run(engine).packages_updated) == ("partial", 2)
    with Session(engine) as session:
        shared = session.scalar(select(models.Package).where(models.Package.name == "shared"))
        assert shared.dependents_count == 2


def test_nothing_loaded_is_a_failure(engine):
    assert load(engine, ["p1"], fake_fetch) == 1
    assert last_run(engine).status == "failed"


def list_file(tmp_path):
    path = tmp_path / "packages.csv"
    path.write_text("ecosystem,name,downloads\n" + "".join(f"pypi,{n},1\n" for n in NAMES),
                    encoding="utf-8")
    return path


@pytest.mark.parametrize("limit,count", [(None, 100), (3, 3), (500, 150)])
def test_limit(tmp_path, limit, count):
    assert ingest.read_list(list_file(tmp_path), ["pypi"], limit) == pypi(*NAMES[:count])


@pytest.mark.parametrize("limit", ["0", "-5"])
def test_limit_below_one_is_rejected(limit, capsys):
    assert ingest.main(["--limit", limit]) == 1
    assert "at least 1" in capsys.readouterr().out


def test_missing_list_file(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(ingest.config, "LIST_PATH", tmp_path / "none.csv")
    assert ingest.main([]) == 1
    assert "build_package_list" in capsys.readouterr().out


def test_stopped_database(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(ingest.config, "LIST_PATH", two_lists(tmp_path))
    monkeypatch.setenv("DATABASE_URL", "postgresql://me:s3cret@localhost:1/db")
    assert ingest.main([]) == 1
    output = capsys.readouterr().out
    assert "localhost:1" in output and "Next step:" in output
    assert "s3cret" not in output and "Traceback" not in output


def test_missing_tables(engine, capsys):
    other = create_engine(engine.url, connect_args={"options": "-c search_path=nowhere"})
    assert ingest.run(other, pypi("p0"), {"pypi": fake_fetch}) == 1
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
    load(engine, NAMES[2:5], fake_fetch)
    first = counts(engine)
    load(engine, NAMES[2:5], fake_fetch)
    assert counts(engine) == first


def test_a_failed_package_keeps_its_earlier_data(engine):
    load(engine, ["p1"], lambda name, stats, known: package(name, summary="old"))
    load(engine, ["p1"], fake_fetch)
    assert find(engine, "p1").summary == "old"


def test_known_version_and_size_are_passed_to_the_fetcher(engine, capsys):
    seen = []

    def fetch(name, stats, known):
        seen.append(known)
        return package(name, size_unchanged=known is not None)

    load(engine, ["a"], fetch)
    load(engine, ["a"], fetch)
    assert seen == [None, ("1.0", 1.5)]
    assert "size unchanged" in capsys.readouterr().out


def test_packages_beyond_the_limit_stay_curated(engine):
    load(engine, ["a", "b"], fake_fetch)
    load(engine, ["a"], fake_fetch)
    b = find(engine, "b")
    assert b.source == "curated" and not b.is_stub


def test_a_stopped_run_is_recorded_and_can_be_run_again(engine, capsys):
    def stopped(name, stats, known):
        if name == "b":
            raise KeyboardInterrupt
        return package(name, dependencies={"shared": None})

    assert load(engine, ["a", "b"], stopped) == 1
    run = last_run(engine)
    assert (run.status, run.packages_updated) == ("failed", 1) and run.finished_at
    assert find(engine, "shared").dependents_count == 1
    assert "Run the same command again" in capsys.readouterr().out
    assert load(engine, ["a", "b"], fake_fetch) == 0
    assert last_run(engine).status == "success"


def two_lists(tmp_path):
    path = list_file(tmp_path)
    with path.open("a", encoding="utf-8") as file:
        file.write("".join(f"npm,{n},\n" for n in NAMES))
    return path


def test_both_ecosystems_by_default_with_the_limit_for_each(tmp_path):
    assert ingest.read_list(two_lists(tmp_path), ["pypi", "npm"], 2) == [
        ("pypi", "p0"), ("pypi", "p1"), ("npm", "p0"), ("npm", "p1")]


@pytest.mark.parametrize("arguments,expected", [
    ([], ["pypi", "pypi", "npm", "npm"]), (["--ecosystem", "npm"], ["npm", "npm"])])
def test_ecosystem_option(monkeypatch, tmp_path, arguments, expected):
    seen = []
    monkeypatch.setattr(ingest.config, "LIST_PATH", two_lists(tmp_path))
    monkeypatch.setattr(ingest.session, "make_engine", lambda: None)
    monkeypatch.setattr(ingest, "run", lambda engine, packages: seen.extend(packages) or 0)
    assert ingest.main(["--limit", "2", *arguments]) == 0
    assert [ecosystem for ecosystem, _ in seen] == expected


def test_a_list_without_npm_names_says_what_to_do(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(ingest.config, "LIST_PATH", list_file(tmp_path))
    assert ingest.main(["--ecosystem", "npm"]) == 1
    assert "build_package_list" in capsys.readouterr().out


def npm_fetch(name, stats, known=None):
    if name == "broken":
        raise http.FetchError("not found")
    return package(name, ecosystem="npm", dependencies={"shared": None}, version="7.0")


def test_each_row_uses_its_own_fetcher(engine, capsys):
    load(engine, ["a"], fake_fetch)
    before = find_in(engine, "pypi", "a")
    both = [("npm", "a"), ("npm", "broken"), ("npm", "b")]
    assert ingest.run(engine, both, {"pypi": fake_fetch, "npm": npm_fetch}) == 0
    assert "Loaded: 2   Failed: 1" in capsys.readouterr().out
    after = find_in(engine, "pypi", "a")
    assert (after.latest_version, after.updated_at) == (before.latest_version, before.updated_at)
    assert find_in(engine, "npm", "a").latest_version == "7.0"


def find_in(engine, ecosystem, name):
    with Session(engine) as session:
        return session.scalar(select(models.Package).where(
            models.Package.ecosystem == ecosystem, models.Package.name == name))


def npm_version(dependencies, maintainers):
    """A stand-in npm fetcher that returns these links."""
    def fetch(name, stats, known=None):
        return package(name, ecosystem="npm", dependencies=dependencies, maintainers=maintainers)
    return fetch


def links_of(engine):
    """(dependency names, maintainer names) stored for every package."""
    link, owner = models.PackageDependency, models.PackageMaintainer
    with Session(engine) as session:
        needed = session.scalars(select(models.Package.name).join(
            link, link.depends_on_id == models.Package.id).order_by(models.Package.name))
        people = session.scalars(select(models.Maintainer.username).join(
            owner, owner.maintainer_id == models.Maintainer.id).order_by(models.Maintainer.username))
        return needed.all(), people.all()


def test_loading_npm_twice_creates_no_duplicates(engine):
    fetchers = {"npm": npm_version({"@scope/x": "^1"}, ["ann", "bo"])}
    ingest.run(engine, [("npm", "a")], fetchers)
    first = counts(engine)
    ingest.run(engine, [("npm", "a")], fetchers)
    assert counts(engine) == first


def test_reloading_npm_replaces_changed_links(engine):
    ingest.run(engine, [("npm", "a")], {"npm": npm_version({"x": None}, ["ann"])})
    ingest.run(engine, [("npm", "a")], {"npm": npm_version({"y": None}, ["bo"])})
    assert links_of(engine) == (["y"], ["bo"])


def test_a_failed_npm_reload_keeps_earlier_data(engine):
    ingest.run(engine, [("npm", "broken")], {"npm": npm_version({"x": None}, ["ann"])})
    assert ingest.run(engine, [("npm", "broken")], {"npm": npm_fetch}) == 1
    assert links_of(engine) == (["x"], ["ann"])
    assert find_in(engine, "npm", "broken").latest_version == "1.0"
