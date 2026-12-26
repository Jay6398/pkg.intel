"""Scores stored packages again, without the internet: python -m src.jobs.score_risk"""
from datetime import date

from sqlalchemy.exc import OperationalError, ProgrammingError

from src import common
from src.db import risk_store, session
from src.risk import score


def score_all(engine, today=None):
    """Score every fully loaded package. Returns how many got each label."""
    today = today or date.today()
    tally = {"high": 0, "medium": 0, "low": 0}
    for package_id, facts in risk_store.scoring_facts(engine):
        total, reasons = score.score(facts, today)
        risk_store.save_score(engine, package_id, total, reasons)
        tally[score.label(total)] += 1
    return tally


def summary(tally):
    return (f"Scored: {sum(tally.values())}   High: {tally['high']}   "
            f"Medium: {tally['medium']}   Low: {tally['low']}")


def run(engine):
    """Returns the exit code: 0 if anything was scored."""
    try:
        tally = score_all(engine)
    except OperationalError as error:
        return common.problem(common.describe_database_error(engine, error),
                              "Start the database, then try again.")
    except ProgrammingError as error:
        return common.problem(common.describe_database_error(engine, error),
                              "Update the tables with `python -m src.jobs.setup_database`.")
    if not sum(tally.values()):
        return common.problem("no packages are loaded.",
                              "Load them with `python -m src.jobs.ingest`.")
    print(summary(tally))
    return 0


def main():
    common.setup()
    try:
        engine = session.make_engine()
    except session.DatabaseSettingError as error:
        return common.problem(str(error), "Copy the line from .env.example and fill it in.")
    return run(engine)


if __name__ == "__main__":
    raise SystemExit(main())
