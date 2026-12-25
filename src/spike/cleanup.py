"""Shows, or with --delete removes, what the database check created."""
import argparse

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.spike import common

TABLE = "spike.sample_package"
SCHEMA = "spike"


def exists(engine, lookup, name):
    with engine.begin() as connection:
        return connection.execute(text(f"SELECT {lookup}('{name}')::text")).scalar() is not None


def drop_schema(engine):
    """Drop the schema only if empty. Without CASCADE, Postgres refuses otherwise."""
    try:
        with engine.begin() as connection:
            connection.execute(text(f"DROP SCHEMA {SCHEMA}"))
    except SQLAlchemyError:
        return f"Kept the {SCHEMA} schema: it holds things this spike did not create."
    return f"Deleted the {SCHEMA} schema."


def cleanup(engine, delete):
    """Returns the lines to print. Deletes only when `delete` is true."""
    has_table = exists(engine, "to_regclass", TABLE)
    if not has_table and not exists(engine, "to_regnamespace", SCHEMA):
        return [f"Nothing to delete: there is no {SCHEMA} schema."]
    lines = []
    if has_table:
        with engine.begin() as connection:
            rows = connection.execute(text(f"SELECT count(*) FROM {TABLE}")).scalar()
            if delete:
                connection.execute(text(f"DROP TABLE {TABLE}"))
        lines.append(f"{'Deleted' if delete else 'Would delete'} table {TABLE} ({rows} rows).")
    if delete:
        return lines + [drop_schema(engine)]
    lines.append(f"Would delete the {SCHEMA} schema if it is then empty.")
    return lines + ["Nothing was deleted. Run again with --delete to delete."]


def main():
    parser = argparse.ArgumentParser(description="Remove the spike's database area.")
    parser.add_argument("--delete", action="store_true", help="really delete")
    arguments = parser.parse_args()
    common.setup()
    try:
        engine = common.make_engine()
    except ValueError as error:
        print(f"  Problem: {error}")
        return 1
    try:
        print("\n".join(cleanup(engine, arguments.delete)))
    except SQLAlchemyError as error:
        print(f"  Problem: {common.describe_database_error(engine, error)}")
        print("  Next step: start the database (specs/001-spike/quickstart.md step 2).")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
