"""Puts one search together: read the query, choose what to compare, collect results."""
from dataclasses import dataclass

from src import config
from src.db import search_store
from src.search import model as search_model
from src.search import query as search_query
from src.search import text as search_text


class NotPrepared(Exception):
    """No package has an embedding yet."""


@dataclass
class SearchResult:
    name: str
    summary: str | None  # None means unknown, here and below
    size_mb: float | None
    direct_dependency_count: int | None
    closeness: float  # at most 1; higher is closer


@dataclass
class SearchAnswer:
    results: list
    left_out: list
    unknown: list
    message: str | None


def to_result(row, closeness):
    return SearchResult(
        row.name, row.summary, row.size_mb, row.direct_dependency_count, round(float(closeness), 3)
    )


def closest(engine, vector, limit, exclude=()):
    rows = search_store.nearest(engine, vector, limit, exclude)
    return [to_result(row, row.closeness) for row in rows]


def embed_text(model, text):
    return search_model.embed(model, [text])[0]


def results_for_name(engine, model, name, limit):
    """The named package first, then the packages closest to it."""
    package = search_store.details(engine, [name])[0]
    if package.embedding is None:  # stored but not prepared yet
        return closest(engine, embed_text(model, name), limit)
    others = closest(engine, package.embedding, limit - 1, exclude=[name])
    return [to_result(package, 1.0)] + others


def comparison_text(engine, parsed):
    """The other words plus what is known about each named package."""
    parts = [parsed.other_words]
    for package in search_store.details(engine, parsed.named):
        described = search_text.build_text(None, package.summary, package.keywords)
        parts.append(described or package.name)
    return ". ".join(part for part in parts if part)


def build_message(left_out, unknown, found):
    """Everything worth explaining, as one string. None if there is nothing."""
    notes = []
    if left_out:
        what = "an alternative to it" if len(left_out) == 1 else "alternatives to them"
        notes.append(f"Left out {' and '.join(left_out)} because you asked for {what}.")
    notes += [f"{name} is not a stored package, so the search used your words." for name in unknown]
    if not found:
        notes.append("No stored package matches this well.")
    return " ".join(notes) or None


def good_enough(results, minimum):
    return [result for result in results if result.closeness >= minimum]


def find(engine, model, query, parsed, limit):
    """The closest packages for a parsed query, before weak matches are dropped."""
    if parsed.kind == "name":
        return results_for_name(engine, model, parsed.named[0], limit)
    compared = comparison_text(engine, parsed) if parsed.named else query
    return closest(engine, embed_text(model, compared), limit, exclude=parsed.named)


def search(engine, model, query, limit, minimum=None):
    """Reads only the database. Returns a SearchAnswer.

    `minimum` overrides the closeness setting; the check command uses it to see all scores.
    """
    minimum = config.MIN_CLOSENESS if minimum is None else minimum
    if not search_store.prepared_count(engine):
        raise NotPrepared
    parsed = search_query.parse(query, search_store.full_names(engine))
    results = good_enough(find(engine, model, query, parsed, limit), minimum)
    left_out = parsed.named if parsed.kind == "comparison" else []
    message = build_message(left_out, parsed.unknown, bool(results))
    return SearchAnswer(results, left_out, parsed.unknown, message)
