"""Check 1: does the data we need exist for 20 PyPI and 20 npm packages?"""
from src.spike import common, config, fetchers

NAME = "Package data"
# What can go wrong while reading one package: a failed request or an unexpected answer.
FETCH_PROBLEMS = (fetchers.FetchError, KeyError, TypeError, ValueError)


def failure(ecosystem, name, source, error):
    reason = str(error) or type(error).__name__
    return {"ecosystem": ecosystem, "name": name, "source": source, "reason": reason}


def collect(stats):
    """Fetch every listed package, carrying on after a failure."""
    packages, failures = [], []
    sources = [
        ("pypi", "PyPI", config.PYPI_PACKAGES, fetchers.fetch_pypi),
        ("npm", "npm", config.NPM_PACKAGES, fetchers.fetch_npm),
    ]
    for ecosystem, source, names, fetch in sources:
        for name in names:
            print(f"  fetching {name} ({ecosystem})", flush=True)
            try:
                packages.append(fetch(name, stats))
            except FETCH_PROBLEMS as error:
                failures.append(failure(ecosystem, name, source, error))
    return packages, failures


def add_vulnerabilities(packages, failures, stats):
    """Fill in vulnerabilities and look up the known vulnerable version."""
    known = None
    try:
        packages = fetchers.add_vulnerabilities(packages, stats)
        known = fetchers.lookup_vulnerabilities(*config.KNOWN_VULNERABLE, stats)
    except FETCH_PROBLEMS as error:
        failures = failures + [failure("all", "vulnerabilities", "OSV", error)]
    return packages, failures, known


def key(entry):
    return (entry["ecosystem"], entry["name"])


def keep_earlier_copies(packages, failures, previous):
    """Add back the last saved copy of any package that failed this time."""
    failed = {key(f) for f in failures}
    collected = {key(p) for p in packages}
    earlier = [p for p in previous if key(p) in failed and key(p) not in collected]
    return packages + earlier


def is_missing(package, field_name):
    value = package.get(field_name)
    if field_name == "maintainers":
        return not value and not package.get("organization")
    if field_name in ("summary", "keywords"):
        return not value
    return value is None  # an empty list and False are real answers


def missing_fields(packages):
    fields = config.ESSENTIAL_FIELDS + config.OPTIONAL_FIELDS
    return [
        (p["ecosystem"], p["name"], f) for p in packages for f in fields if is_missing(p, f)
    ]


def count_by_field(missing):
    totals = {}
    for _, _, field_name in missing:
        totals[field_name] = totals.get(field_name, 0) + 1
    return totals


def find_problems(missing, failures, rate_limited, known):
    problems = []
    if failures:
        problems.append(f"{len(failures)} request(s) failed")
    if rate_limited:
        problems.append(f"a source limited requests {len(rate_limited)} time(s)")
    essential = [m for m in missing if m[2] in config.ESSENTIAL_FIELDS]
    if essential:
        problems.append(f"{len(essential)} essential value(s) missing")
    if not any(v["severity"] for v in known or []):
        problems.append("no severity found for the known vulnerable version")
    return problems


def find_warnings(packages, missing):
    warnings = [
        f"{field_name} missing for {count} package(s)"
        for field_name, count in count_by_field(missing).items()
        if field_name in config.OPTIONAL_FIELDS
    ]
    unrated = sum(
        not v["severity"] for p in packages for v in p.get("vulnerabilities") or []
    )
    if unrated:
        warnings.append(f"{unrated} vulnerability(ies) with no severity")
    return warnings


def judge(packages, failures, rate_limited, known, downloaded_bytes):
    """Apply the pass rule. Takes plain values, so it can be tested without a network."""
    missing = missing_fields(packages)
    problems = find_problems(missing, failures, rate_limited, known)
    return common.CheckResult(
        name=NAME,
        passed=not problems,
        measurements={
            "packages saved": len(packages),
            "failed requests": len(failures),
            "downloaded for PyPI sizes": f"{downloaded_bytes / fetchers.MB:.1f} MB",
        },
        warnings=find_warnings(packages, missing),
        problem="; ".join(problems),
        fallback=config.FALLBACKS[NAME] if problems else "",
    )


def print_details(packages, failures):
    for f in failures:
        print(f"  failed: {f['name']} ({f['ecosystem']}, {f['source']}): {f['reason']}")
    missing = missing_fields(packages)
    for ecosystem, name, field_name in missing:
        print(f"  missing: {field_name} for {name} ({ecosystem})")
    for field_name, count in count_by_field(missing).items():
        print(f"  total missing {field_name}: {count}")


def previous_packages(path):
    try:
        return common.load_data(path)["packages"]
    except (common.MissingDataError, ValueError, KeyError):
        return []


def run(path=common.DATA_PATH):
    """Collect, save and judge. Returns the result."""
    print(NAME)
    stats = fetchers.new_stats()
    packages, failures = collect(stats)
    packages, failures, known = add_vulnerabilities(packages, failures, stats)
    packages = keep_earlier_copies(packages, failures, previous_packages(path))
    common.save_data({"packages": packages, "failures": failures}, path)
    print_details(packages, failures)
    return judge(
        packages, failures, stats["rate_limited"], known, stats["downloaded_bytes"]
    )


def main():
    common.setup()
    result = run()
    print(common.format_result(result))
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
