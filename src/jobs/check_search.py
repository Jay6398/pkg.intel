"""Judges the search with the test queries: python -m src.jobs.check_search"""
import json
import time

from sqlalchemy.exc import OperationalError, ProgrammingError

from src import common, config
from src.db import session
from src.search import engine as search_engine
from src.search import model

TOP = 5  # an expected package must be in the first five
NEEDED = 0.8  # share of queries that must succeed
MAX_SECONDS = 1.0


def run_query(engine, search_model, item):
    """One timed search, plus the closeness of every result with no minimum."""
    ecosystem = item.get("ecosystem")
    started = time.perf_counter()
    answer = search_engine.search(engine, search_model, item["query"], config.MAX_RESULTS,
                                  ecosystem=ecosystem)
    seconds = time.perf_counter() - started
    everything = search_engine.search(engine, search_model, item["query"], config.MAX_RESULTS,
                                      minimum=-1.0, ecosystem=ecosystem)
    scores = {label(result): result.closeness for result in everything.results}
    return {**item, "names": [label(r) for r in answer.results], "seconds": seconds,
            "scores": scores}


def label(result):
    return f"{result.ecosystem}:{result.name}"


def bare(found):
    """The name without its ecosystem. A scoped npm name has no ":" of its own."""
    return found.split(":", 1)[-1]


def matches(found, expected):
    """True if "ecosystem:name" is expected, written with or without the ecosystem."""
    return found in expected or bare(found) in expected


def hit(outcome):
    return any(matches(name, outcome["expected"]) for name in outcome["names"][:TOP])


def keeps_named_out(outcome):
    return not set(outcome["left_out"]) & {bare(name) for name in outcome["names"]}


def share(name, outcomes, worked, needed=NEEDED):
    """One criterion as (name, passed, "how many of how many")."""
    good = sum(1 for outcome in outcomes if worked(outcome))
    passed = bool(outcomes) and good >= needed * len(outcomes)
    return name, passed, f"{good} of {len(outcomes)}"


def judge(outcomes):
    """The success criteria of the spec."""
    groups = {group: [o for o in outcomes if o["group"] == group]
              for group in ("ordinary", "comparison", "no_match", "npm")}
    # Comparisons in the npm group must leave the named package out too.
    compared = groups["comparison"] + [o for o in groups["npm"] if o["left_out"]]
    return [
        share("SC-001", groups["ordinary"], hit),
        share("SC-002", compared, keeps_named_out, needed=1.0),
        share("SC-003", groups["comparison"], hit),
        share("SC-004", groups["no_match"], lambda o: not o["names"]),
        share("SC-005", outcomes, lambda o: o["seconds"] < MAX_SECONDS, needed=0.95),
        share("npm", groups["npm"], hit),
    ]


def print_query(outcome):
    top = list(outcome["scores"].items())[:TOP]
    kept = set(outcome["names"])
    # A star marks an expected package; brackets mark one dropped as too weak.
    parts = [f"{'*' if matches(name, outcome['expected']) else ''}{name} {score:.2f}" for name, score in top]
    parts = [part if name in kept else f"({part})" for part, (name, _) in zip(parts, top)]
    print(f"[{outcome['group']}] {outcome['query']}\n    {', '.join(parts)}")


def score_range(label, scores):
    if scores:
        print(f"{label}: {min(scores):.2f} to {max(scores):.2f}")


def print_ranges(outcomes):
    """The numbers needed to choose the minimum closeness."""
    def best_expected(group):
        found = [[s for n, s in o["scores"].items() if matches(n, o["expected"])]
                 for o in outcomes if o["group"] == group]
        return [max(scores) for scores in found if scores]

    score_range("Typed queries, best expected match", best_expected("ordinary"))
    score_range("Comparisons, best expected match", best_expected("comparison"))
    score_range("npm queries, best expected match", best_expected("npm"))
    score_range("No-match queries, closest package",
                [max(o["scores"].values()) for o in outcomes
                 if o["group"] == "no_match" and o["scores"]])


def run(engine, search_model, queries):
    """Returns the exit code: 0 only if every criterion passes."""
    outcomes = [run_query(engine, search_model, item) for item in queries]
    for outcome in outcomes:
        print_query(outcome)
    print("----")
    print_ranges(outcomes)
    print(f"Minimum closeness now: {config.MIN_CLOSENESS}")
    results = judge(outcomes)
    for name, passed, count in results:
        print(f"{name}: {'PASS' if passed else 'FAIL'} ({count})")
    return 0 if all(passed for _, passed, _ in results) else 1


def main():
    common.setup()
    try:
        queries = json.loads(config.TEST_QUERIES_PATH.read_text(encoding="utf-8"))
        engine = session.make_engine()
        return run(engine, model.load_model(), queries)
    except (FileNotFoundError, json.JSONDecodeError):
        return common.problem("data/test_queries.json is missing or unreadable.",
                              "Restore it from Git.")
    except (session.DatabaseSettingError, model.ModelError) as error:
        return common.problem(str(error), "Fix that, then run the same command again.")
    except search_engine.NotPrepared:
        return common.problem("no package is ready to search.",
                              "Run `python -m src.jobs.prepare_search`.")
    except (OperationalError, ProgrammingError) as error:
        return common.problem(common.describe_database_error(engine, error),
                              "Start the database and run `python -m src.jobs.setup_database`.")


if __name__ == "__main__":
    raise SystemExit(main())
