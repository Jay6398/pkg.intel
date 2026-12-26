"""Reads the public lists of popular PyPI and npm packages."""
import re

from packaging.utils import canonicalize_name

from src import config
from src.fetchers import http, npm

# One line of the npm list, such as:   'react',
NPM_LINE = re.compile(r"^\s*'([^'\n]+)',?\s*$", re.MULTILINE)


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


def fetch_top_npm_packages(stats, size):
    """The first `size` entries as (name, None), most depended-on first.

    The list is a JavaScript file. Only the quoted names are read; nothing in it is run.
    """
    text = http.request(config.NPM_RANKING_URL, stats).content.decode("utf-8")
    names = NPM_LINE.findall(text)[:size]
    if len(names) < size:
        raise http.FetchError(f"the npm list has only {len(names)} of {size} packages")
    if not all(npm.is_valid_name(name) for name in names):
        raise http.FetchError("the npm list has a name that npm does not allow")
    return [(name, None) for name in names]
