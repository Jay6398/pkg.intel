"""Check 2: do plain-English searches find sensible packages?"""
from src.spike import common, config, embeddings

NAME = "Search quality"


def first_expected_rank(ranked_names, expected):
    """Position (from 1) of the first expected package, or None if it is not there."""
    for position, name in enumerate(ranked_names, start=1):
        if name in expected:
            return position
    return None


def failed(problem, next_step):
    return common.CheckResult(NAME, False, problem=problem, fallback=next_step)


def judge(results, package_count):
    """Apply the pass rule. `results` maps each query to all package names, best first."""
    missed, ranks = [], []
    for query, ranked_names in results.items():
        rank = first_expected_rank(ranked_names, config.QUERIES[query])
        ranks.append(str(rank or "not found"))
        if rank is None or rank > config.TOP_N:
            missed.append(f'"{query}"')
    matched = len(results) - len(missed)
    passed = matched >= config.MIN_QUERIES_MATCHED
    total = len(config.PYPI_PACKAGES) + len(config.NPM_PACKAGES)
    warnings = []
    if package_count < total:
        warnings.append(f"only {package_count} of {total} packages were saved")
    return common.CheckResult(
        name=NAME,
        passed=passed,
        measurements={
            "queries matched": f"{matched} of {len(results)}",
            "first expected ranks": ", ".join(ranks),
        },
        warnings=warnings,
        problem="" if passed else f"no expected package for {', '.join(missed)}",
        fallback="" if passed else config.FALLBACKS[NAME],
    )


def search_all(model, packages):
    """For each query, every package as ((ecosystem, name), score), best first."""
    labels = [(p["ecosystem"], p["name"]) for p in packages]
    vectors = embeddings.embed(model, [embeddings.build_text(p) for p in packages])
    queries = list(config.QUERIES)
    query_vectors = embeddings.embed(model, queries)
    return {
        query: embeddings.rank(vector, vectors, labels)
        for query, vector in zip(queries, query_vectors)
    }


def print_query(query, ranked):
    print(f'  "{query}"')
    for position, ((ecosystem, name), score) in enumerate(ranked[: config.TOP_N], start=1):
        print(f"     {position}. {name} ({ecosystem})    {score:.2f}")
    names = [name for (_, name), _ in ranked]
    print(f"     first expected package: rank {first_expected_rank(names, config.QUERIES[query])}")


def run(path=common.DATA_PATH):
    """Search the saved packages and judge. Returns the result."""
    print(NAME)
    try:
        packages = common.load_data(path)["packages"]
        model = embeddings.load_model()
    except common.MissingDataError as error:
        return failed(str(error), "Run the package data check, then this one again.")
    except embeddings.ModelError as error:
        return failed(str(error), "Fix the cause above, then run this check again.")
    if not packages:
        return failed("The saved package data is empty.", "Run `python -m src.spike.check_data`.")
    found = search_all(model, packages)
    for query, ranked in found.items():
        print_query(query, ranked)
    names = {query: [n for (_, n), _ in ranked] for query, ranked in found.items()}
    return judge(names, len(packages))


def main():
    common.setup()
    result = run()
    print(common.format_result(result))
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
