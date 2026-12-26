"""The web API: python -m uvicorn src.api.app:app"""
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import timezone

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError, ProgrammingError

from src import common, config
from src.db import session, status_store
from src.details import service as details_service
from src.graph import service as graph_service
from src.search import engine as search_engine
from src.search import model as search_model

QUERY_RULE = f"The query must be between 1 and {config.MAX_QUERY_LENGTH} characters."
LIMIT_RULE = f"The limit must be a whole number from 1 to {config.MAX_RESULTS}."
ECOSYSTEM_RULE = "The ecosystem must be pypi or npm."

# Fixed sentences, so an answer can never contain a password or an address.
PROBLEMS = {
    RequestValidationError: (422, LIMIT_RULE),
    OperationalError: (503, "The database cannot be reached. Check that it is running."),
    ProgrammingError: (503, "The database tables are missing or old. "
                            "Run `python -m src.jobs.setup_database`."),
    search_engine.NotPrepared: (503, "No package is ready to search. "
                                     "Run `python -m src.jobs.prepare_search`."),
    search_model.ModelError: (503, "The search model could not be loaded. "
                                   "Check the terminal where the app is running."),
    graph_service.NotTracked: (404, "This package is not tracked."),
    Exception: (500, "Something went wrong."),
}


def error_answer(status, sentence):
    return JSONResponse({"error": sentence}, status_code=status)


def add_error_answers(app):
    for error_type, (status, sentence) in PROBLEMS.items():
        # The default values remember this loop step's status and sentence.
        def handler(request, error, status=status, sentence=sentence):
            return error_answer(status, sentence)

        app.add_exception_handler(error_type, handler)


def try_loading(model_loader):
    """The model, or None. The app still starts, and searches explain the problem."""
    try:
        return model_loader()
    except search_model.ModelError as error:
        print(f"Problem: {error}")
        return None


def data_updated(engine):
    """The older of the jobs' latest dates, so the data is never called fresher than it is."""
    finished = [status_store.last_finished(engine, job) for job in config.UPDATE_JOBS]
    if None in finished:
        return None
    return min(finished).astimezone(timezone.utc).date()


def add_graph_endpoints(app):
    # ":path" lets the name contain "/", as scoped npm names such as @types/node do.
    @app.get("/graph/{ecosystem}/{name:path}")
    def graph(request: Request, ecosystem: str, name: str):
        if ecosystem not in config.ECOSYSTEMS:
            return error_answer(422, ECOSYSTEM_RULE)
        return graph_service.dependency_graph(request.app.state.engine, ecosystem, name)

    @app.get("/blast-radius/{ecosystem}/{name:path}")
    def blast_radius(request: Request, ecosystem: str, name: str):
        if ecosystem not in config.ECOSYSTEMS:
            return error_answer(422, ECOSYSTEM_RULE)
        return graph_service.blast_radius(request.app.state.engine, ecosystem, name)


def add_package_endpoint(app):
    @app.get("/packages/{ecosystem}/{name:path}")
    def package(request: Request, ecosystem: str, name: str):
        if ecosystem not in config.ECOSYSTEMS:
            return error_answer(422, ECOSYSTEM_RULE)
        return details_service.package_details(request.app.state.engine, ecosystem, name)


def create_app(engine=None, model_loader=search_model.load_model):
    """Tests pass in their own database and model."""

    # "lifespan" is FastAPI's hook for work done once, when the app starts.
    @asynccontextmanager
    async def lifespan(app):
        if engine is None:
            common.setup()
        app.state.engine = engine if engine is not None else session.make_engine()
        app.state.model = try_loading(model_loader)
        yield

    app = FastAPI(title="Package Intelligence", lifespan=lifespan)
    add_error_answers(app)

    @app.get("/search")
    def search(request: Request, q: str = "",
               limit: int = Query(config.DEFAULT_RESULTS, ge=1, le=config.MAX_RESULTS),
               ecosystem: str | None = None):
        query = q.strip()
        if not 1 <= len(query) <= config.MAX_QUERY_LENGTH:
            return error_answer(422, QUERY_RULE)
        if ecosystem is not None and ecosystem not in config.ECOSYSTEMS:
            return error_answer(422, ECOSYSTEM_RULE)
        if request.app.state.model is None:
            raise search_model.ModelError
        answer = search_engine.search(request.app.state.engine, request.app.state.model,
                                      query, limit, ecosystem=ecosystem)
        return {"query": query, **asdict(answer)}

    @app.get("/status")
    def status(request: Request):
        return {"data_updated": data_updated(request.app.state.engine)}

    add_graph_endpoints(app)
    add_package_endpoint(app)
    return app


app = create_app()
