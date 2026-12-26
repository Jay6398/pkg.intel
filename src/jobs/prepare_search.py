"""Makes stored packages searchable: python -m src.jobs.prepare_search"""
from sqlalchemy.exc import DataError, IntegrityError, OperationalError, ProgrammingError

from src import common, config
from src.db import search_store, session, store
from src.search import model, text

# What can go wrong with one package without affecting the others.
PACKAGE_PROBLEMS = (RuntimeError, ValueError, DataError, IntegrityError)


def outdated(rows):
    """(row, text) for each package that is new or has changed."""
    found = []
    for row in rows:
        built = text.build_text(row.name, row.summary, row.keywords)
        if row.embedded_from != text.embedded_from(config.MODEL_NAME, built):
            found.append((row, built))
    return found


def prepare_one(engine, search_model, row, built):
    """Embed and save one package. Returns (worked, text for the progress line)."""
    try:
        vector = model.embed(search_model, [built])[0]
        marker = text.embedded_from(config.MODEL_NAME, built)
        search_store.save_embedding(engine, row.id, vector, marker)
    except PACKAGE_PROBLEMS as error:
        first_line = (str(error).splitlines() or [type(error).__name__])[0]
        return False, f"FAILED: {common.hide_passwords(first_line)}"
    return True, "prepared"


def prepare_all(engine, waiting, model_loader):
    """Prepare each waiting package. Returns how many worked and failed."""
    tally = {"prepared": 0, "failed": 0}
    search_model = model_loader() if waiting else None  # loading is slow, so only if needed
    for number, (row, built) in enumerate(waiting, start=1):
        worked, note = prepare_one(engine, search_model, row, built)
        tally["prepared" if worked else "failed"] += 1
        print(f"[{number:>{len(str(len(waiting)))}}/{len(waiting)}] {row.ecosystem:<4} {row.name:<28} {note}", flush=True)
    return tally


def run(engine, model_loader=model.load_model):
    """Returns the exit code: 1 if it could not run or everything it tried failed."""
    try:
        rows = search_store.preparation_rows(engine)
        waiting = outdated(rows)
        tally = prepare_all(engine, waiting, model_loader)
        stubs = store.count_stubs(engine)
    except model.ModelError as error:
        return common.problem(str(error), "Fix that, then run the same command again.")
    except OperationalError as error:
        return common.problem(
            common.describe_database_error(engine, error),
            "Start the database, then try again.",
        )
    except ProgrammingError as error:
        return common.problem(
            common.describe_database_error(engine, error),
            "Update the tables with `python -m src.jobs.setup_database`.",
        )
    print(f"----\nPrepared: {tally['prepared']}   Already up to date: {len(rows) - len(waiting)}   "
          f"Stubs skipped: {stubs}   Failed: {tally['failed']}")
    return 1 if tally["failed"] and not tally["prepared"] else 0


def main():
    common.setup()
    try:
        engine = session.make_engine()
    except session.DatabaseSettingError as error:
        return common.problem(str(error), "Copy the line from .env.example and fill it in.")
    return run(engine)


if __name__ == "__main__":
    raise SystemExit(main())
