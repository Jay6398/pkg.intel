"""Puts one search together: read the query, choose what to compare, collect results."""
from dataclasses import dataclass
from datetime import date

from src import config
from src.db import search_store
from src.risk import score as risk
from src.search import language, names
from src.search import model as search_model
from src.search import query as search_query
from src.search import text as search_text


class NotPrepared(Exception):
    """No package has an embedding yet."""


LANGUAGE_OF = {"pypi": "Python", "npm": "JavaScript"}


@dataclass
class SearchResult:
    ecosystem: str
    name: str
    summary: str | None  # None means unknown, here and below
    size_mb: float | None
    direct_dependency_count: int | None
    closeness: float  # at most 1; higher is closer
    risk_score: int | None  # 0 to 100; None means not scored, never zero
    risk_label: str
    risk_reasons: list
    last_release: date | None


@dataclass
class SearchAnswer:
    results: list
    left_out: list
    unknown: list
    message: str | None


def to_result(row, closeness):
    total = None if row.risk_score is None else int(row.risk_score)
    return SearchResult(
        row.ecosystem, row.name, row.summary, row.size_mb, row.direct_dependency_count,
        round(float(closeness), 3), total, risk.label(total), row.risk_reasons or [],
        row.last_release,
    )


def closest(engine, vector, limit, ecosystem=None, exclude=()):
    rows = search_store.nearest(engine, vector, limit, ecosystem, exclude)
    return [to_result(row, row.closeness) for row in rows]


def embed_text(model, text):
    return search_model.embed(model, [text])[0]


def described(package):
    """What is known about a package, without its name. The name if nothing is known."""
    return search_text.build_text(None, package.summary, package.keywords) or package.name


def vector_for_named(model, packages):
    """What to compare the other packages with, when the query is only a name."""
    if len(packages) > 1:  # the same name in both ecosystems
        return embed_text(model, ". ".join(described(package) for package in packages))
    if packages[0].embedding is None:  # stored but not prepared yet
        return embed_text(model, packages[0].name)
    return packages[0].embedding


def results_for_name(engine, model, named, limit, ecosystem):
    """The named packages first, then the packages closest to them."""
    packages = search_store.details(engine, named)
    first = [to_result(package, 1.0) for package in packages
             if package.embedding is not None and ecosystem in (None, package.ecosystem)][:limit]
    vector = vector_for_named(model, packages)
    return first + closest(engine, vector, limit - len(first), ecosystem, exclude=named)


def comparison_text(engine, parsed):
    """The other words plus what is known about each named package."""
    parts = [parsed.other_words]
    parts += [described(package) for package in search_store.details(engine, parsed.named)]
    return ". ".join(part for part in parts if part)


def build_message(left_out, unknown, found, ignored=None):
    """Everything worth explaining, as one string. None if there is nothing."""
    notes = []
    if ignored:
        asked, chosen = ignored
        notes.append(f"You asked for {LANGUAGE_OF[asked]} packages, but the ecosystem is set to "
                     f"{chosen}, so the language in the query was ignored.")
    if left_out:
        what = "an alternative to it" if len(left_out) == 1 else "alternatives to them"
        notes.append(f"Left out {' and '.join(left_out)} because you asked for {what}.")
    notes += [f"{name} is not a stored package, so the search used your words." for name in unknown]
    if not found:
        notes.append("No stored package matches this well.")
    return " ".join(notes) or None


def good_enough(results, minimum):
    return [result for result in results if result.closeness >= minimum]


def find(engine, model, query, parsed, limit, ecosystem):
    """The closest packages for a parsed query, before weak matches are dropped."""
    if parsed.kind == "name":
        return results_for_name(engine, model, parsed.named, limit, ecosystem)
    compared = comparison_text(engine, parsed) if parsed.named else query
    return closest(engine, embed_text(model, compared), limit, ecosystem, exclude=parsed.named)


def search(engine, model, query, limit, minimum=None, ecosystem=None):
    """Reads only the database. Returns a SearchAnswer.

    `ecosystem` limits the results and wins over a language named in the query.
    `minimum` overrides the closeness setting; the check command uses it to see all scores.
    """
    minimum = config.MIN_CLOSENESS if minimum is None else minimum
    if not search_store.prepared_count(engine):
        raise NotPrepared
    asked, words = language.read(query)
    index = names.build_index(search_store.full_packages(engine))
    parsed = search_query.parse(words, index)
    found = find(engine, model, words, parsed, limit, ecosystem or asked)
    results = good_enough(found, minimum)
    compared = parsed.named if parsed.kind == "comparison" else []
    left_out = list(dict.fromkeys(name for _, name in compared))  # each name once
    ignored = (asked, ecosystem) if ecosystem and asked and asked != ecosystem else None
    message = build_message(left_out, parsed.unknown, bool(results), ignored)
    return SearchAnswer(results, left_out, parsed.unknown, message)


def similar(engine, ecosystem, name, embedding, count):
    """The closest other packages of the same ecosystem, from the stored embedding. No model needed."""
    if embedding is None:
        return []
    found = closest(engine, embedding, count, ecosystem, exclude=[(ecosystem, name)])
    return good_enough(found, config.MIN_CLOSENESS)
