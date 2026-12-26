"""Loads packages into the database: python -m src.jobs.ingest [--limit N]"""
import argparse
import csv

from sqlalchemy.exc import DataError, IntegrityError, OperationalError, ProgrammingError

from src import common, config
from src.db import session, store
from src.fetchers import http, pypi

# What can go wrong with one package: a failed request, or data that cannot be used.
PACKAGE_PROBLEMS = (http.FetchError, KeyError, TypeError, ValueError, DataError, IntegrityError)


def problem(text, next_step):
    print(f"Problem: {text}\nNext step: {next_step}")
    return 1


def read_list(path, limit):
    """The first `limit` PyPI names in the list file (the default if no limit)."""
    with path.open(encoding="utf-8", newline="") as file:
        names = [row["name"] for row in csv.DictReader(file) if row["ecosystem"] == "pypi"]
    return names[: limit or config.DEFAULT_LIMIT]


def describe(data):
    count = "unknown" if data.dependencies is None else len(data.dependencies)
    notes = [f"{count} dependencies"] + data.warnings
    if data.size_unchanged:
        notes.append("size unchanged")
    return f"loaded ({', '.join(notes)})"


def load_one(engine, name, fetch, stats):
    """Fetch and save one package. Returns (worked, text for the progress line)."""
    try:
        data = fetch(name, stats, store.stored_release(engine, name))
        store.save_package(engine, data)
    except PACKAGE_PROBLEMS as error:
        first_line = (str(error).splitlines() or [type(error).__name__])[0]
        return False, f"FAILED: {common.hide_passwords(first_line)}"
    return True, describe(data)


def load_all(engine, names, fetch, tally):
    """Load each name, printing progress and counting results in `tally`."""
    stats = http.new_stats()
    width = len(str(len(names)))
    for number, name in enumerate(names, start=1):
        worked, text = load_one(engine, name, fetch, stats)
        tally["loaded" if worked else "failed"] += 1
        print(f"[{number:>{width}}/{len(names)}] {name:<28} {text}", flush=True)


def status_for(tally, finished):
    if not finished or tally["loaded"] == 0:
        return "failed"
    return "partial" if tally["failed"] else "success"


def load_and_record(engine, names, fetch, tally):
    """Load the packages inside a run record, which is closed even if the run is stopped."""
    run_id = store.start_run(engine)
    finished = False
    try:
        load_all(engine, names, fetch, tally)
        finished = True
    finally:  # runs also after Ctrl+C or an error
        store.recount_dependents(engine)
        store.finish_run(engine, run_id, tally["loaded"], status_for(tally, finished))


def run(engine, names, fetch=pypi.fetch_package):
    """Returns the exit code: 0 if anything loaded."""
    tally = {"loaded": 0, "failed": 0}
    try:
        load_and_record(engine, names, fetch, tally)
        print(f"----\nLoaded: {tally['loaded']}   Failed: {tally['failed']}   "
              f"Stubs in database: {store.count_stubs(engine)}")
    except KeyboardInterrupt:
        return problem(
            f"the load was stopped after {tally['loaded']} package(s).",
            "Run the same command again to finish.",
        )
    except OperationalError as error:
        return problem(
            common.describe_database_error(engine, error),
            "Start it (specs/002-data-foundation/quickstart.md step 2), then try again.",
        )
    except ProgrammingError as error:
        return problem(
            common.describe_database_error(engine, error),
            "Create the tables with `python -m src.jobs.setup_database`.",
        )
    return 0 if tally["loaded"] else 1


def main(arguments=None):
    parser = argparse.ArgumentParser(description="Load popular packages.")
    parser.add_argument("--limit", type=int, help="how many to load from the top of the list")
    limit = parser.parse_args(arguments).limit
    if limit is not None and limit < 1:
        return problem("the limit must be at least 1.", "Use for example --limit 10.")
    common.setup()
    try:
        names = read_list(config.LIST_PATH, limit)
    except (FileNotFoundError, KeyError):
        return problem(
            "the package list is missing or unreadable.",
            "Create it with `python -m src.jobs.build_package_list`.",
        )
    try:
        engine = session.make_engine()
    except session.DatabaseSettingError as error:
        return problem(str(error), "Copy the line from .env.example and fill it in.")
    return run(engine, names)


if __name__ == "__main__":
    raise SystemExit(main())
