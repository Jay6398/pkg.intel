"""Reads the size of a package's whole dependency tree from deps.dev."""
from urllib.parse import quote

from packaging.version import InvalidVersion, Version

from src import config
from src.fetchers import http


def levels_below_root(nodes, edges):
    """How many steps the farthest package is from the first one, by the shortest way."""
    needs = {}
    for edge in edges:
        needs.setdefault(edge["fromNode"], []).append(edge["toNode"])
    seen, level, depth = {0}, {0}, 0
    while True:
        # Only packages not met before, so a loop of dependencies ends.
        level = {child for node in level for child in needs.get(node, [])} - seen
        if not level:
            return depth
        seen |= level
        depth += 1


def package_url(ecosystem, name):
    # safe="" also encodes "/" and "@", which scoped npm names contain.
    return f"{config.DEPSDEV_URL}/systems/{ecosystem}/packages/{quote(name, safe='')}"


def dependency_tree(ecosystem, name, version, stats):
    """(packages pulled in, levels), or None if deps.dev does not know.

    Raises FetchError when the request itself fails, so it can be asked again.
    """
    url = f"{package_url(ecosystem, name)}/versions/{quote(version, safe='')}:dependencies"
    try:
        data = http.request(url, stats).json()
    except http.NotFound:
        return None
    if data.get("error") or not data.get("nodes"):
        return None
    return len(data["nodes"]) - 1, levels_below_root(data["nodes"], data.get("edges") or [])


def stable(version):
    """A version that can be compared, or None for a pre-release or an unreadable one."""
    try:
        found = Version(version)
    except (InvalidVersion, TypeError):
        return None
    return None if found.is_prerelease else found


def earlier_versions(ecosystem, name, current, stats, newer_than=None):
    """Stable versions below the current one (and above `newer_than`), highest first."""
    top, bottom = stable(current), stable(newer_than)
    if top is None:
        return []
    try:
        data = http.request(package_url(ecosystem, name), stats).json()
    except http.NotFound:
        return []
    numbers = [item["versionKey"]["version"] for item in data.get("versions") or []]
    wanted = [
        number for number in numbers
        if stable(number) and stable(number) < top and (bottom is None or stable(number) > bottom)
    ]
    return sorted(wanted, key=stable, reverse=True)[:config.MAX_EARLIER_VERSIONS]


def newest_tree(ecosystem, name, current, stats, newer_than=None):
    """(version, packages, levels) for the current version, else the newest earlier one.

    `newer_than` is the version of a tree already stored: nothing at or below it is wanted.
    None if deps.dev has nothing better than that.
    """
    answer = dependency_tree(ecosystem, name, current, stats)
    if answer:
        return (current, *answer)
    for version in earlier_versions(ecosystem, name, current, stats, newer_than):
        answer = dependency_tree(ecosystem, name, version, stats)
        if answer:
            return (version, *answer)
    return None
