from datetime import datetime, timezone

import pytest
from sqlalchemy.orm import Session

from src import config
from src.db import models, session, store
from src.jobs import refresh_risk
from src.tests.test_api import ask


def add_run(engine, job_name, day, status="success"):
    finished = None if day is None else datetime(2026, 12, day, 12, tzinfo=timezone.utc)
    with Session(engine) as db, db.begin():
        db.add(models.IngestRun(job_name=job_name, status=status, finished_at=finished))


def updated(engine):
    status, body = ask(engine, "/status")
    assert status == 200
    return body["data_updated"]


def test_the_job_names_match_the_jobs():
    assert config.UPDATE_JOBS == (store.JOB_NAME, refresh_risk.JOB_NAME)


def test_the_older_of_the_two_latest_dates(engine):
    for job, day in [("ingest", 10), ("ingest", 20), ("refresh_risk", 5), ("refresh_risk", 15)]:
        add_run(engine, job, day)
    assert updated(engine) == "2026-12-15"


def test_partial_runs_count_but_failed_and_running_ones_do_not(engine):
    add_run(engine, "ingest", 10, "partial")
    add_run(engine, "refresh_risk", 11)
    add_run(engine, "ingest", 20, "failed")
    add_run(engine, "ingest", None, "running")
    assert updated(engine) == "2026-12-10"


@pytest.mark.parametrize("job", ["ingest", "refresh_risk"])
def test_unknown_when_one_job_never_ran(engine, job):
    add_run(engine, job, 10)
    assert updated(engine) is None


def test_database_that_cannot_be_reached():
    broken = session.make_engine("postgresql://nobody:hunter2@127.0.0.1:1/none")
    status, body = ask(broken, "/status")
    assert status == 503 and "cannot be reached" in body["error"] and "hunter2" not in str(body)


def test_missing_tables(engine, monkeypatch):
    from sqlalchemy.exc import ProgrammingError

    from src.db import status_store

    def missing(engine, job_name):
        raise ProgrammingError("select", {}, Exception("no table"))

    monkeypatch.setattr(status_store, "last_finished", missing)
    status, body = ask(engine, "/status")
    assert status == 503 and "setup_database" in body["error"]
