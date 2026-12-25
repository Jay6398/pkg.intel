"""Check 4: does the search model fit in memory?"""
import argparse
import subprocess
import sys

import psutil

from src.spike import common, config, embeddings

NAME = "Memory"
# The first run downloads the model, so allow plenty of time.
TIMEOUT_SECONDS = 600


def peak_memory_mb():
    """The most memory this process has used so far."""
    info = psutil.Process().memory_info()
    # Windows records the peak ("peak_wset"). Elsewhere only the current use is here.
    return getattr(info, "peak_wset", info.rss) / (1024 * 1024)


def measure():
    """Runs in its own process: load the model, embed one text, print the peak."""
    common.setup()
    try:
        embeddings.embed(embeddings.load_model(), ["a lightweight alternative to pandas"])
    except embeddings.ModelError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"{peak_memory_mb():.1f}")
    return 0


def judge(peak_mb):
    passed = peak_mb < config.MEMORY_LIMIT_MB
    warnings = []
    if passed and peak_mb >= config.MEMORY_WARNING_MB:
        warnings.append("close to the limit; a Linux host may use a different amount")
    return common.CheckResult(
        name=NAME,
        passed=passed,
        measurements={
            "peak memory": f"{peak_mb:.0f} MB",
            "limit": f"{config.MEMORY_LIMIT_MB} MB",
        },
        warnings=warnings,
        problem="" if passed else "the model needs too much memory",
        fallback="" if passed else config.FALLBACKS[NAME],
    )


def failed(problem):
    return common.CheckResult(
        NAME, False, problem=problem, fallback="Fix the cause above, then run this check again."
    )


def run():
    """Measure in a separate process, so nothing loaded here is counted."""
    print(NAME)
    command = [sys.executable, "-m", "src.spike.check_memory", "--measure"]
    try:
        process = subprocess.run(
            command, capture_output=True, text=True, errors="replace",
            cwd=common.ROOT_DIR, timeout=TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return failed("measuring took too long")
    lines = process.stdout.strip().splitlines()
    if process.returncode == 0:
        try:
            return judge(float(lines[-1]))
        except (IndexError, ValueError):
            return failed("the measuring process did not report a number")
    errors = process.stderr.strip().splitlines()
    return failed(errors[-1] if errors else "the measuring process stopped unexpectedly")


def main():
    parser = argparse.ArgumentParser(description="Measure the search model's memory.")
    parser.add_argument("--measure", action="store_true", help="used by the check itself")
    if parser.parse_args().measure:
        return measure()
    common.setup()
    result = run()
    print(common.format_result(result))
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
