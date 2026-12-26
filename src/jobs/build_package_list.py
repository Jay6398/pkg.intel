"""Saves the package list: python -m src.jobs.build_package_list"""
import csv

from src import common, config
from src.fetchers import http, top_packages


def write_list(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Write a temporary file first, so a crash cannot leave half a list behind.
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["ecosystem", "name", "downloads"])
        writer.writerows(["pypi", name, downloads] for name, downloads in rows)
    temporary.replace(path)


def run(path=config.LIST_PATH):
    """Returns the exit code."""
    try:
        rows = top_packages.fetch_top_packages(http.new_stats(), config.LIST_SIZE)
    except (http.FetchError, ValueError) as error:
        print(f"Problem: {error}")
        print("Next step: check the internet connection and run this again. "
              "The old list was not changed.")
        return 1
    write_list(rows, path)
    print(f"Saved {len(rows)} package names to {path}")
    return 0


def main():
    common.setup()
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
