"""When the data was last updated. Reads only."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.db import models

Run = models.IngestRun


def last_finished(engine, job_name):
    """When the job last finished with at least some success, or None."""
    query = select(func.max(Run.finished_at)).where(
        Run.job_name == job_name, Run.status.in_(("success", "partial"))
    )
    with Session(engine) as session:
        return session.scalar(query)
