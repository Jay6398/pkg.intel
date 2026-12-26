"""Reads known vulnerabilities from OSV.dev."""
from dataclasses import dataclass
from datetime import date

from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version

from src import config
from src.fetchers import http

NAMES = {"pypi": "PyPI", "npm": "npm"}  # how OSV writes the ecosystems
BATCH_SIZE = 1000  # the most OSV accepts in one request
# The severity words OSV records use, lowest first. Ours say "medium" for "moderate".
WORDS = {"LOW": "low", "MODERATE": "medium", "HIGH": "high", "CRITICAL": "critical"}
ORDER = ("unknown", "low", "medium", "high", "critical")
# A request can fail, or succeed with an answer that is not shaped as expected.
PROBLEMS = (http.FetchError, KeyError, TypeError, ValueError)


@dataclass
class Vulnerability:
    """One issue, however many records describe it."""

    osv_id: str
    severity: str  # one of ORDER
    affected_versions: str | None
    fixed_version: str | None
    published: date | None


def query_for(ecosystem, name, version):
    return {"package": {"name": name, "ecosystem": NAMES[ecosystem]}, "version": version}


def ask_batch(queries, stats):
    """One list of IDs per query, following further pages."""
    found = [[] for _ in queries]
    waiting = list(enumerate(queries))
    while waiting:
        body = {"queries": [query for _, query in waiting]}
        answer = http.request(f"{config.OSV_URL}/querybatch", stats, json=body).json()
        next_round = []
        for (position, query), result in zip(waiting, answer["results"], strict=True):
            found[position] += [item["id"] for item in result.get("vulns") or []]
            token = result.get("next_page_token")
            if token:
                next_round.append((position, {**query, "page_token": token}))
        waiting = next_round
    return found


def affecting_ids(packages, stats):
    """The IDs for each (ecosystem, name, version), asked in batches."""
    queries = [query_for(*package) for package in packages]
    found = []
    for start in range(0, len(queries), BATCH_SIZE):
        found += ask_batch(queries[start:start + BATCH_SIZE], stats)
    return found


def fetch_records(ids, stats):
    """The full record of each ID. An ID that cannot be read is left out."""
    records = {}
    for vulnerability_id in sorted(ids):
        try:
            url = f"{config.OSV_URL}/vulns/{vulnerability_id}"
            records[vulnerability_id] = http.request(url, stats).json()
        except PROBLEMS:
            continue
    return records


def group(records):
    """Records that share an ID or alias describe one issue."""
    groups = []  # (all names of the issue, its records)
    for record in records:
        names = {record["id"], *(record.get("aliases") or [])}
        members = [record]
        for other_names, other_members in [g for g in groups if g[0] & names]:
            names |= other_names
            members = other_members + members
        groups = [g for g in groups if not g[0] & names] + [(names, members)]
    return [members for _, members in groups]


def severity(record):
    word = (record.get("database_specific") or {}).get("severity")
    return WORDS.get(str(word).upper(), "unknown")


def same_package(entry, ecosystem, name):
    package = entry.get("package") or {}
    if package.get("ecosystem") != NAMES[ecosystem]:
        return False
    other = package.get("name", "")
    if ecosystem == "pypi":  # PyPI treats "Jinja2" and "jinja2" as one name
        return canonicalize_name(other) == canonicalize_name(name)
    return other == name


def version_ranges(record, ecosystem, name):
    """The lists of events for this package. Ranges of Git commits are not versions."""
    return [
        found["events"]
        for entry in record.get("affected") or [] if same_package(entry, ecosystem, name)
        for found in entry.get("ranges") or [] if found.get("type") != "GIT"
    ]


def range_text(events):
    """Events such as introduced 0, fixed 2.0 written as ">=0,<2.0"."""
    signs = {"introduced": ">=", "fixed": "<", "last_affected": "<="}
    parts = []
    for event in events:
        for kind, version in event.items():
            if kind == "introduced" and parts:
                parts.append(" || ")  # a second, separate range begins
            elif parts:
                parts.append(",")
            parts.append(signs.get(kind, "") + version)
    return "".join(parts)


def parsed(version):
    """A version that can be compared, or None."""
    try:
        return Version(version)
    except (InvalidVersion, TypeError):
        return None


def first_fix_above(ranges, current):
    """The lowest "fixed" version above the current one, or None."""
    now = parsed(current)
    fixes = [event["fixed"] for events in ranges for event in events if "fixed" in event]
    above = [fix for fix in fixes if now and parsed(fix) and parsed(fix) > now]
    return min(above, key=parsed, default=None)


def combine(members, ecosystem, name, version):
    """One Vulnerability from the records of one issue."""
    # GitHub's records ("GHSA-") state a severity, so their ID and ranges are preferred.
    members = sorted(members, key=lambda r: (not r["id"].startswith("GHSA-"), r["id"]))
    ranges = [version_ranges(record, ecosystem, name) for record in members]
    texts = dict.fromkeys(range_text(events) for events in next(filter(None, ranges), []))
    dates = [record["published"][:10] for record in members if record.get("published")]
    return Vulnerability(
        osv_id=members[0]["id"],
        severity=max((severity(record) for record in members), key=ORDER.index),
        affected_versions=" || ".join(texts) or None,
        fixed_version=first_fix_above([e for found in ranges for e in found], version),
        published=date.fromisoformat(min(dates)) if dates else None,
    )


def merge(records, ecosystem, name, version):
    """The open issues among a package's records, each once."""
    open_records = [record for record in records if not record.get("withdrawn")]
    merged = [combine(members, ecosystem, name, version) for members in group(open_records)]
    return sorted(merged, key=lambda found: found.osv_id)


def find(packages, stats):
    """{(ecosystem, name): [Vulnerability, ...]} for (ecosystem, name, version) tuples.

    A package with a record that could not be read is left out, so nothing of it is changed.
    Raises FetchError if the main question fails.
    """
    ids = affecting_ids(packages, stats)
    records = fetch_records({i for found in ids for i in found}, stats)
    result = {}
    for (ecosystem, name, version), found in zip(packages, ids):
        if all(i in records for i in found):
            result[(ecosystem, name)] = merge(
                [records[i] for i in found], ecosystem, name, version)
    return result
