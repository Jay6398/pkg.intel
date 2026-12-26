"""Reads one package from npm."""
import re
from datetime import date

from src import config
from src.fetchers import http
from src.fetchers.package import PackageData, read_keywords

MB = 1024 * 1024
# The characters npm allows, with an optional "@scope/" in front. Old packages have capitals.
NAME = re.compile(r"(@[a-z0-9~-][a-z0-9._~-]*/)?[a-z0-9~-][a-z0-9._~-]*", re.IGNORECASE)
MAX_NAME_LENGTH = 214  # npm's own limit


def is_valid_name(name):
    """True if the name is safe to put in a web address."""
    return len(name) <= MAX_NAME_LENGTH and NAME.fullmatch(name) is not None


def registry_dependency(name, wanted):
    """(name, version range) if it comes from the registry, else None."""
    if wanted.startswith("npm:"):  # an "alias": installed under another name
        target = wanted.removeprefix("npm:")
        at = target.rfind("@")  # the first character may be the "@" of a scope
        return (target[:at], target[at + 1:] or None) if at > 0 else (target, None)
    # A version range has no ":" or "/". Web, Git and file addresses do.
    if ":" in wanted or "/" in wanted:
        return None
    return name, wanted or None


def read_dependencies(release):
    """Regular dependencies and required peers, without optional ones."""
    peer_notes = release.get("peerDependenciesMeta") or {}
    wanted = {
        name: version_range
        for name, version_range in (release.get("peerDependencies") or {}).items()
        if not peer_notes.get(name, {}).get("optional")
    }
    wanted.update(release.get("dependencies") or {})  # the regular range wins over the peer one
    for name in release.get("optionalDependencies") or {}:
        wanted.pop(name, None)
    found = (registry_dependency(name, value) for name, value in wanted.items())
    return dict(item for item in found if item)


def keyword_list(value):
    """npm keywords are usually a list, sometimes one string."""
    if isinstance(value, str):
        return read_keywords(value)
    return [word.strip() for word in value or [] if isinstance(word, str) and word.strip()]


def fetch_weekly_downloads(name, stats):
    """Last week's downloads, or None if they cannot be collected."""
    try:
        data = http.request(f"{config.NPM_DOWNLOADS_URL}/{name}", stats).json()
        return int(data["downloads"])
    except (http.FetchError, KeyError, TypeError, ValueError):
        return None


def latest_release(data):
    """(version, its details) of the version tagged "latest"."""
    try:
        version = data["dist-tags"]["latest"]
        return version, data["versions"][version]
    except (KeyError, TypeError):
        raise http.FetchError("no published version") from None


def collect_warnings(size_mb, downloads):
    warnings = [] if size_mb is not None else ["size not measured"]
    if downloads is None:
        warnings.append("weekly downloads not collected")
    return warnings


def fetch_package(name, stats, known=None):
    """Everything about one package, as PackageData.

    `known` is not needed: npm states the size, so there is nothing to measure.
    """
    if not is_valid_name(name):
        raise http.FetchError("not a valid npm package name")
    data = http.request(f"{config.NPM_URL}/{name}", stats).json()
    version, release = latest_release(data)
    unpacked = (release.get("dist") or {}).get("unpackedSize")
    size_mb = None if unpacked is None else round(unpacked / MB, 3)
    released = (data.get("time") or {}).get(version)
    downloads = fetch_weekly_downloads(name, stats)
    return PackageData(
        ecosystem="npm",
        name=name,
        version=version,
        summary=release.get("description") or None,
        size_mb=size_mb,
        dependencies=read_dependencies(release),
        maintainers=sorted({m["name"] for m in data.get("maintainers") or [] if m.get("name")}),
        organisation=None,
        last_release=date.fromisoformat(released[:10]) if released else None,
        is_deprecated=bool(release.get("deprecated")),
        warnings=collect_warnings(size_mb, downloads),
        keywords=keyword_list(release.get("keywords")),
        weekly_downloads=downloads,
    )
