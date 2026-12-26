"""Reads the public list of the most downloaded PyPI packages."""
from packaging.utils import canonicalize_name

from src import config
from src.fetchers import http


def fetch_top_packages(stats, size):
    """The first `size` entries as (name, downloads), most downloaded first."""
    data = http.request(config.TOP_PACKAGES_URL, stats).json()
    try:
        rows = [
            (canonicalize_name(row["project"]), int(row["download_count"]))
            for row in data["rows"][:size]
        ]
    except (KeyError, TypeError, ValueError):
        raise http.FetchError("the ranked list is not in the expected form") from None
    if len(rows) < size:
        raise http.FetchError(f"the ranked list has only {len(rows)} of {size} packages")
    return rows
