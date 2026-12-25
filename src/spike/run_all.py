"""Runs all four checks, prints a summary and writes src/spike/RESULTS.md."""
import time
from datetime import datetime

from src.spike import check_data, check_database, check_memory, check_search, common, config

RESULTS_PATH = common.SPIKE_DIR / "RESULTS.md"
CHECKS = [
    (module.NAME, module.run)
    for module in (check_data, check_search, check_database, check_memory)
]


def run_one(name, check):
    """Run one check. A crash counts as a failure, so the others still run."""
    try:
        result = check()
    except Exception as error:  # deliberately broad: any bug must not stop the run
        message = common.hide_passwords(f"{type(error).__name__}: {error}")
        result = common.CheckResult(
            name, False, problem=f"the check crashed: {message}",
            fallback=f"Run the {name.lower()} check on its own to see the full error.",
        )
    print(common.format_result(result), end="\n\n", flush=True)
    return result


def word(passed):
    return "PASS" if passed else "FAIL"


def format_summary(results):
    lines = []
    for result in results:
        lines.append(f"{word(result.passed)}  {result.name}")
        if not result.passed:
            lines.append(f"      Next step: {result.fallback}")
    lines += ["----", f"{word(all(r.passed for r in results))}  Overall"]
    return "\n".join(lines)


def cell(value):
    """Make text safe inside a Markdown table."""
    return str(value).replace("|", "\\|").replace("\n", " ")


def table_row(result):
    measurements = "; ".join(f"{k}: {v}" for k, v in result.measurements.items())
    return f"| {cell(result.name)} | {word(result.passed)} | {cell(measurements or '-')} |"


def bullet_section(title, lines):
    return ["", f"## {title}", ""] + ([f"- {line}" for line in lines] or ["None."])


def results_markdown(results, when, seconds):
    lines = [
        "# Spike results",
        "",
        "Written by `python -m src.spike.run_all`. Each full run replaces this file.",
        "",
        f"- Date: {when:%Y-%m-%d %H:%M}",
        f"- Run time: {seconds / 60:.1f} minutes",
        "",
        f"**Overall: {word(all(r.passed for r in results))}**",
        "",
        "| Check | Result | Measurements |",
        "|---|---|---|",
    ] + [table_row(r) for r in results]
    warnings = [f"{r.name}: {w}" for r in results for w in r.warnings]
    steps = [
        f"{r.name}: {r.problem}. Next step: {r.fallback}" for r in results if not r.passed
    ]
    lines += bullet_section("Warnings", warnings)
    lines += bullet_section("Failures and next steps", steps)
    lines += bullet_section("What a PASS does not show", config.NOT_PROVEN)
    return "\n".join(lines) + "\n"


def run_all(checks=CHECKS, path=RESULTS_PATH, now=None):
    """Returns True only if every check passed."""
    start = time.perf_counter()
    results = [run_one(name, check) for name, check in checks]
    seconds = time.perf_counter() - start
    path.write_text(results_markdown(results, now or datetime.now(), seconds), encoding="utf-8")
    print(format_summary(results))
    return all(r.passed for r in results)


def main():
    common.setup()
    return 0 if run_all() else 1


if __name__ == "__main__":
    raise SystemExit(main())
