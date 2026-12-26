"""Saves the package list: python -m src.jobs.build_package_list [--ecosystem pypi|npm]"""
import argparse
import csv

from src import common, config
from src.fetchers import http, top_packages

HEADER = ["ecosystem", "name", "downloads"]


def fetch_rows(ecosystem, stats):
    """The (ecosystem, name, downloads) rows of one ranked list."""
    fetch = {
        "pypi": top_packages.fetch_top_packages,
        "npm": top_packages.fetch_top_npm_packages,
    }[ecosystem]
    return [(ecosystem, name, downloads) for name, downloads in fetch(stats, config.LIST_SIZE)]


def kept_rows(path, ecosystem):
    """One ecosystem's rows from the old file, unchanged. None if there is no file."""
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as file:
        return [[row[column] for column in HEADER] for row in csv.DictReader(file)
                if row["ecosystem"] == ecosystem]


def write_list(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Write a temporary file first, so a crash cannot leave half a list behind.
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(HEADER)
        writer.writerows(rows)  # None is written as an empty value
    temporary.replace(path)


def run(path=config.LIST_PATH, ecosystems=config.ECOSYSTEMS):
    """Rebuild the chosen ecosystems and keep the others. Returns the exit code."""
    stats, rows = http.new_stats(), []
    try:
        # Everything is collected before anything is written.
        for ecosystem in config.ECOSYSTEMS:
            chosen = ecosystem in ecosystems
            rows += fetch_rows(ecosystem, stats) if chosen else kept_rows(path, ecosystem)
    except (http.FetchError, KeyError, ValueError) as error:
        print(f"Problem: {error}")
        print("Next step: check the internet connection and run this again. "
              "The old list was not changed.")
        return 1
    write_list(rows, path)
    print(f"Saved {len(rows)} package names to {path}")
    return 0


def main(arguments=None):
    parser = argparse.ArgumentParser(description="Save the lists of popular packages.")
    parser.add_argument("--ecosystem", choices=config.ECOSYSTEMS, help="rebuild only this one")
    chosen = parser.parse_args(arguments).ecosystem
    common.setup()
    return run(ecosystems=[chosen] if chosen else config.ECOSYSTEMS)


if __name__ == "__main__":
    raise SystemExit(main())
