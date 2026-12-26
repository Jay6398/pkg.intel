"""One function per part of the score.

Each returns (value, reason). The value runs from 0 (no risk) to 1 (full risk), or is None
when it cannot be measured.
"""
from collections import Counter

from src.risk import config

DAYS_PER_MONTH = 30.44


def unknown(why):
    return None, f"Unknown ({why}), left out"


def plural(number, word):
    return f"{number} {word}" if number == 1 else f"{number} {word}s"


def open_text(severities):
    """For example "1 high open vulnerability" or "2 open vulnerabilities (1 high, 1 low)"."""
    if severities == ["unknown"]:
        return "1 open vulnerability (severity unknown, counted as medium)"
    if len(severities) == 1:
        return f"1 {severities[0]} open vulnerability"
    counts = Counter(severities)
    order = [s for s in config.SEVERITY_POINTS if s in counts]  # worst first
    detail = ", ".join(f"{counts[s]} {s}" for s in order)
    note = "; unknown counted as medium" if "unknown" in counts else ""
    return f"{len(severities)} open vulnerabilities ({detail}{note})"


def vulnerabilities(severities):
    """`severities` is one word per open vulnerability, or None if never checked."""
    if severities is None:
        return unknown("vulnerabilities not checked for this version")
    if not severities:
        return 0, "No open vulnerabilities"
    most = config.WEIGHTS["vulnerabilities"]
    points = sum(config.SEVERITY_POINTS[severity] for severity in severities)
    return min(points, most) / most, open_text(severities)


def maintainers(count, organisation):
    """`organisation` means a team owns the package, so it does not rest on one person."""
    if organisation:
        return 0, "Owned by an organisation"
    if not count:
        return unknown("no maintainers published")
    text = "One maintainer" if count == 1 else f"{count} maintainers"
    return config.MAINTAINER_RISK.get(count, 0), text


def age_text(days):
    months = int(days / DAYS_PER_MONTH)
    if not months:
        return "this month"
    years, months = divmod(months, 12)
    words = [plural(years, "year")] if years else []
    words += [plural(months, "month")] if months else []
    return " ".join(words) + " ago"


def staleness(last_release, today):
    if last_release is None:
        return unknown("no release date published")
    days = (today - last_release).days
    value = (days - config.FRESH_DAYS) / (config.STALE_DAYS - config.FRESH_DAYS)
    return min(max(value, 0), 1), f"Last release {age_text(days)}"


def depth(package_count, levels, from_version=None):
    """The size and depth of the whole dependency tree, averaged.

    `from_version` names the earlier version the tree belongs to, if it is not the current one.
    """
    if package_count is None:
        return unknown("dependency tree not known")
    size = min(package_count / config.MAX_TREE_PACKAGES, 1)
    deep = min(levels / config.MAX_TREE_LEVELS, 1)
    text = "No dependencies" if not package_count else (
        f"{plural(package_count, 'package')} in the tree, {plural(levels, 'level')}")
    if from_version:
        text += f" (from version {from_version})"
    return (size + deep) / 2, text


def deprecation(deprecated):
    return (1, "Marked deprecated") if deprecated else (0, "Not deprecated")
