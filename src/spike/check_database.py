"""Check 3: can the database store the packages and search them quickly?"""
import time

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Column, Integer, MetaData, Table, Text, UniqueConstraint, delete, func, select, text,
    tuple_,
)
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError

from src.spike import common, config, embeddings

NAME = "Database"
SCHEMA = "spike"  # a schema is a named folder inside a database
VECTOR_LENGTH = 384  # numbers per embedding from the search model

TABLE = Table(
    "sample_package",
    MetaData(schema=SCHEMA),
    Column("id", Integer, primary_key=True),
    Column("ecosystem", Text, nullable=False),
    Column("name", Text, nullable=False),
    Column("summary", Text),
    Column("embedding", Vector(VECTOR_LENGTH), nullable=False),
    UniqueConstraint("ecosystem", "name"),
)


def create_table(connection):
    connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))  # enables pgvector
    connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}"))
    TABLE.create(connection, checkfirst=True)


def make_rows(model, packages):
    vectors = embeddings.embed(model, [embeddings.build_text(p) for p in packages])
    return [
        {"ecosystem": p["ecosystem"], "name": p["name"], "summary": p.get("summary"),
         "embedding": vector}
        for p, vector in zip(packages, vectors)
    ]


def save_rows(connection, rows):
    """Make the table match the rows: remove old ones, then insert or update."""
    keys = [(row["ecosystem"], row["name"]) for row in rows]
    connection.execute(delete(TABLE).where(tuple_(TABLE.c.ecosystem, TABLE.c.name).not_in(keys)))
    statement = insert(TABLE).values(rows)
    # "On conflict" updates the existing row, so running twice makes no duplicates.
    connection.execute(statement.on_conflict_do_update(
        index_elements=["ecosystem", "name"],
        set_={"summary": statement.excluded.summary, "embedding": statement.excluded.embedding},
    ))


def timed_search(connection, query_vector):
    """The most similar packages, and the seconds the database took."""
    distance = TABLE.c.embedding.cosine_distance(query_vector)  # 0 means identical
    query = select(TABLE.c.name, TABLE.c.ecosystem, distance).order_by(distance)
    start = time.perf_counter()
    found = connection.execute(query.limit(config.TOP_N)).all()
    return found, time.perf_counter() - start


def store_and_search(engine, rows, query_vector):
    """Returns the number of rows stored, the search results and the search time."""
    with engine.begin() as connection:  # saved together at the end, or not at all
        create_table(connection)
        save_rows(connection, rows)
    with engine.connect() as connection:
        stored = connection.execute(select(func.count()).select_from(TABLE)).scalar()
        found, seconds = timed_search(connection, query_vector)
    return stored, found, seconds


def judge(stored, saved, found_count, seconds):
    problems = []
    if stored != saved:
        problems.append(f"{stored} rows stored for {saved} saved packages")
    if found_count != config.TOP_N:
        problems.append(f"the search returned {found_count} results, not {config.TOP_N}")
    if seconds >= config.MAX_SEARCH_SECONDS:
        problems.append(f"the search took {seconds:.2f} seconds")
    total = len(config.PYPI_PACKAGES) + len(config.NPM_PACKAGES)
    warnings = [] if saved >= total else [f"only {saved} of {total} packages were saved"]
    return common.CheckResult(
        name=NAME,
        passed=not problems,
        measurements={"packages stored": stored, "search time": f"{seconds * 1000:.1f} ms"},
        warnings=warnings,
        problem="; ".join(problems),
        fallback=config.FALLBACKS[NAME] if problems else "",
    )


def failed(problem, next_step=config.FALLBACKS[NAME]):
    return common.CheckResult(NAME, False, problem=problem, fallback=next_step)


def run(path=common.DATA_PATH):
    """Store the saved packages, search once and judge. Returns the result."""
    print(NAME)
    try:
        packages = common.load_data(path)["packages"]
        if not packages:
            raise common.MissingDataError("The saved package data is empty.")
        engine = common.make_engine()
        model = embeddings.load_model()
    except common.MissingDataError as error:
        return failed(str(error), "Run `python -m src.spike.check_data`, then this check again.")
    except (ValueError, embeddings.ModelError) as error:
        return failed(str(error), "Fix the cause above, then run this check again.")
    query = next(iter(config.QUERIES))
    query_vector = embeddings.embed(model, [query])[0]
    try:
        stored, found, seconds = store_and_search(engine, make_rows(model, packages), query_vector)
    except SQLAlchemyError as error:
        return failed(common.describe_database_error(engine, error))
    print(f'  "{query}"')
    for position, (name, ecosystem, distance) in enumerate(found, start=1):
        print(f"     {position}. {name} ({ecosystem})    {1 - distance:.2f}")
    return judge(stored, len(packages), len(found), seconds)


def main():
    common.setup()
    result = run()
    print(common.format_result(result))
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
