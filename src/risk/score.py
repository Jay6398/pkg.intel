"""Combines the parts into one score from 0 to 100, with the reasons."""
from dataclasses import dataclass
from datetime import date

from src.risk import config, parts


@dataclass
class Facts:
    """What is known about one package. None means unknown."""

    severities: list | None  # one word per open vulnerability
    maintainers: int
    organisation: bool
    last_release: date | None
    package_count: int | None  # in the whole dependency tree
    levels: int | None
    deprecated: bool
    tree_from: str | None = None  # set when the tree is from an earlier version


def measure(facts, today):
    """{part: (value, reason)}, in the order of the weights."""
    return {
        "vulnerabilities": parts.vulnerabilities(facts.severities),
        "maintainers": parts.maintainers(facts.maintainers, facts.organisation),
        "staleness": parts.staleness(facts.last_release, today),
        "depth": parts.depth(facts.package_count, facts.levels, facts.tree_from),
        "deprecation": parts.deprecation(facts.deprecated),
    }


def whole(number):
    return int(number + 0.5)  # halves go up; Python's round() would not always do that


def minimum_for(severities):
    """The lowest score allowed with these open vulnerabilities."""
    return max((config.MINIMUM_SCORES.get(s, 0) for s in severities or []), default=0)


def score(facts, today):
    """(score, reasons). A part that is unknown is left out and the others are scaled up."""
    measured = measure(facts, today)
    known = sum(config.WEIGHTS[part] for part, (value, _) in measured.items() if value is not None)
    points = {
        part: None if value is None else value * config.WEIGHTS[part] * 100 / known
        for part, (value, _) in measured.items()
    }
    total = whole(sum(p for p in points.values() if p is not None))
    reasons = [
        {"part": part, "points": None if points[part] is None else whole(points[part]),
         "text": text}
        for part, (_, text) in measured.items()
    ]
    minimum = minimum_for(facts.severities)
    if minimum > total:
        total = minimum
        reasons[0]["text"] += f"; score raised to the minimum of {minimum}"
    return total, reasons


def label(total):
    if total is None:
        return "not scored"
    if total >= config.HIGH_FROM:
        return "high"
    return "medium" if total >= config.MEDIUM_FROM else "low"
