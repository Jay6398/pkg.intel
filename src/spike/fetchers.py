"""Every call to PyPI, npm and OSV."""
import io
import re
import time
import zipfile

import requests
from packaging.requirements import InvalidRequirement, Requirement

from src.spike import config

TAIL_BYTES = 1024 * 1024
MB = 1024 * 1024
OSV_ECOSYSTEMS = {"pypi": "PyPI", "npm": "npm"}

# Dependencies are judged for one fixed system, so every computer gives the same answer.
REFERENCE_SYSTEM = {
    "python_version": "3.12", "python_full_version": "3.12.0", "sys_platform": "linux",
    "platform_system": "Linux", "platform_machine": "x86_64", "os_name": "posix",
    "implementation_name": "cpython", "platform_python_implementation": "CPython",
    "extra": "",
}
# Wheels built for Python 3.12 on 64-bit Linux ("abi3" wheels also work on newer Pythons).
LINUX_WHEEL = re.compile(
    r"-(cp312-cp312|cp3([2-9]|1[0-2])-abi3|py3-none|py2\.py3-none)-\S*manylinux\S*x86_64"
)


class FetchError(Exception):
    """A request that failed for good."""


def new_stats():
    """Counters that the request functions fill in."""
    return {"rate_limited": [], "downloaded_bytes": 0}


def request(url, stats, method="GET", headers=None, **options):
    """Send one request politely, retrying a few times."""
    headers = {"User-Agent": config.USER_AGENT, **(headers or {})}
    reason = ""
    for attempt in range(config.TRIES):
        time.sleep(config.PAUSE_SECONDS + attempt * 2)  # wait longer before each retry
        try:
            response = requests.request(
                method, url, headers=headers, timeout=config.TIMEOUT_SECONDS, **options
            )
        except requests.RequestException as error:
            reason = f"could not connect ({type(error).__name__})"
            continue
        if response.status_code in (200, 206):
            return response
        if response.status_code == 404:
            raise FetchError(f"not found: {url}")
        if response.status_code == 429:
            stats["rate_limited"].append(url)
        reason = f"HTTP {response.status_code}"
        if response.status_code != 429 and response.status_code < 500:
            break
    raise FetchError(f"{reason}: {url}")


# --- PyPI -------------------------------------------------------------------

def pypi_dependencies(lines, has_wheel):
    """Names a normal install always brings in. None means unknown."""
    if lines is None:
        # With a wheel, PyPI's null means "none". Without one it may not know.
        return [] if has_wheel else None
    names = set()
    for line in lines:
        try:
            requirement = Requirement(line)
        except InvalidRequirement:
            continue
        # A "marker" is the condition after ";", such as sys_platform == "win32".
        if requirement.marker is None or requirement.marker.evaluate(REFERENCE_SYSTEM):
            names.add(requirement.name.lower())
    return sorted(names)


def choose_wheel(files):
    """The wheel pip would pick: one built for Linux, else a universal one."""
    wheels = [f for f in files if f["packagetype"] == "bdist_wheel"]
    linux = [f for f in wheels if LINUX_WHEEL.search(f["filename"])]
    universal = [f for f in wheels if f["filename"].endswith("none-any.whl")]
    return (linux + universal + [None])[0]


def zip_unpacked_bytes(tail):
    """Add up file sizes from the list at the end of a ZIP. None if it is cut off."""
    try:
        with zipfile.ZipFile(io.BytesIO(tail)) as archive:
            return sum(entry.file_size for entry in archive.infolist())
    except (zipfile.BadZipFile, ValueError, OSError):
        return None


def wheel_size_mb(wheel, stats):
    if wheel is None:
        return None
    # "Range" asks for only the end of the file. The start is worked out from the file size,
    # because PyPI rejects "the last 1 MB" of a file that is smaller than 1 MB.
    start = max(0, wheel["size"] - TAIL_BYTES)
    response = request(wheel["url"], stats, headers={"Range": f"bytes={start}-"})
    stats["downloaded_bytes"] += len(response.content)
    size = zip_unpacked_bytes(response.content)
    return None if size is None else round(size / MB, 3)


def pypi_keywords(text):
    """PyPI gives keywords as one string, split by commas or by spaces."""
    text = text or ""
    words = text.split(",") if "," in text else text.split()
    return [word.strip() for word in words if word.strip()] or None


def pypi_deprecated(info, project_status):
    return bool(
        project_status in ("deprecated", "archived")
        or "Development Status :: 7 - Inactive" in info.get("classifiers", [])
        or info.get("yanked")
    )


def pypi_project_status(name, stats):
    accept = {"Accept": "application/vnd.pypi.simple.v1+json"}
    data = request(f"{config.PYPI_URL}/simple/{name}/", stats, headers=accept).json()
    return (data.get("project-status") or {}).get("status")


def fetch_pypi(name, stats):
    data = request(f"{config.PYPI_URL}/pypi/{name}/json", stats).json()
    info, files = data["info"], data["urls"]
    ownership = data.get("ownership") or {}
    people = sorted({role["user"] for role in ownership.get("roles") or []})
    has_wheel = any(f["packagetype"] == "bdist_wheel" for f in files)
    uploads = [f["upload_time"][:10] for f in files]
    return {
        "ecosystem": "pypi",
        "name": name,
        "version": info.get("version"),
        "summary": info.get("summary") or None,
        "keywords": pypi_keywords(info.get("keywords")),
        "unpacked_size_mb": wheel_size_mb(choose_wheel(files), stats),
        "maintainers": people or None,
        "organization": ownership.get("organization"),
        "dependencies": pypi_dependencies(info.get("requires_dist"), has_wheel),
        "last_release": max(uploads) if uploads else None,
        "deprecated": pypi_deprecated(info, pypi_project_status(name, stats)),
        "vulnerabilities": None,
    }


# --- npm --------------------------------------------------------------------

def npm_dependencies(release):
    """Regular dependencies plus required peers, without optional ones."""
    optional = set(release.get("optionalDependencies") or {})
    peer_info = release.get("peerDependenciesMeta") or {}
    peers = {
        name for name in release.get("peerDependencies") or {}
        if not peer_info.get(name, {}).get("optional")
    }
    return sorted((set(release.get("dependencies") or {}) | peers) - optional)


def fetch_npm(name, stats):
    data = request(f"{config.NPM_URL}/{name}", stats).json()
    version = data["dist-tags"]["latest"]
    release = data["versions"][version]
    size = release.get("dist", {}).get("unpackedSize")
    keywords = release.get("keywords")
    if isinstance(keywords, str):
        keywords = pypi_keywords(keywords)
    released = data.get("time", {}).get(version)
    return {
        "ecosystem": "npm",
        "name": name,
        "version": version,
        "summary": release.get("description") or None,
        "keywords": keywords or None,
        "unpacked_size_mb": None if size is None else round(size / MB, 3),
        "maintainers": [m["name"] for m in data.get("maintainers") or []] or None,
        "organization": None,
        "dependencies": npm_dependencies(release),
        "last_release": released[:10] if released else None,
        "deprecated": bool(release.get("deprecated")),
        "vulnerabilities": None,
    }


# --- OSV (vulnerabilities) --------------------------------------------------

def osv_query(ecosystem, name, version):
    package = {"name": name, "ecosystem": OSV_ECOSYSTEMS[ecosystem]}
    return {"package": package, "version": version}


def vulnerability_ids(queries, stats):
    """One list of IDs per query, following further pages."""
    found = [[] for _ in queries]
    waiting = list(enumerate(queries))
    while waiting:
        body = {"queries": [query for _, query in waiting]}
        answer = request(f"{config.OSV_URL}/querybatch", stats, "POST", json=body).json()
        next_round = []
        for (position, query), result in zip(waiting, answer["results"]):
            found[position] += [v["id"] for v in result.get("vulns") or []]
            if result.get("next_page_token"):
                token = result["next_page_token"]
                next_round.append((position, {**query, "page_token": token}))
        waiting = next_round
    return found


def vulnerability_severity(vulnerability_id, stats):
    """A word such as MODERATE if there is one, else the CVSS code, else None."""
    data = request(f"{config.OSV_URL}/vulns/{vulnerability_id}", stats).json()
    word = (data.get("database_specific") or {}).get("severity")
    codes = data.get("severity") or []
    return word or (codes[0].get("score") if codes else None)


def with_severity(ids, stats):
    return [{"id": i, "severity": vulnerability_severity(i, stats)} for i in ids]


def add_vulnerabilities(packages, stats):
    """A copy of the packages with their vulnerabilities filled in."""
    askable = [p for p in packages if p["version"]]
    queries = [osv_query(p["ecosystem"], p["name"], p["version"]) for p in askable]
    found = {}
    for package, ids in zip(askable, vulnerability_ids(queries, stats)):
        found[(package["ecosystem"], package["name"])] = with_severity(ids, stats)
    return [
        {**p, "vulnerabilities": found.get((p["ecosystem"], p["name"]))} for p in packages
    ]


def lookup_vulnerabilities(ecosystem, name, version, stats):
    ids = vulnerability_ids([osv_query(ecosystem, name, version)], stats)[0]
    return with_severity(ids, stats)
