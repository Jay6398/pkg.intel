"""Creates or updates the tables: python -m src.jobs.setup_database"""
import os

from sqlalchemy.exc import OperationalError, SQLAlchemyError

from src import common
from src.db import migrate, models, session


def problem(text, next_step):
    print(f"Problem: {text}\nNext step: {next_step}")
    return 1


def run():
    """Returns the exit code: 0 when the tables are ready, else 1."""
    try:
        engine = session.make_engine()
    except session.DatabaseSettingError as error:
        return problem(str(error), "Copy the line from .env.example and fill it in.")
    try:
        migrate.upgrade(os.environ["DATABASE_URL"])
    except OperationalError as error:
        return problem(
            common.describe_database_error(engine, error),
            "Start it (specs/002-data-foundation/quickstart.md step 2), then try again.",
        )
    except SQLAlchemyError as error:
        return problem(
            common.describe_database_error(engine, error),
            "Check that the database user may create tables and the vector extension.",
        )
    names = ", ".join(sorted(models.Base.metadata.tables))
    print(f"The tables are ready at {common.database_place(engine)}: {names}")
    return 0


def main():
    common.setup()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
