"""Reads one package from PyPI."""
import io
import re
import zipfile
from dataclasses import dataclass, field
from datetime import date

from packaging.requirements import InvalidRequirement, Requirement
from packaging.utils import canonicalize_name

from src import config
from src.fetchers import http

TAIL_BYTES = 1024 * 1024
MB = 1024 * 1024
# Wheels built for Python 3.12 on 64-bit Linux ("abi3" wheels also work on newer Pythons).
LINUX_WHEEL = re.compile(
    r"-(cp312-cp312|cp3([2-9]|1[0-2])-abi3|py3-none|py2\.py3-none)-\S*manylinux\S*x86_64"
)


@dataclass
class PackageData:
    """What is stored about one package."""

    name: str
    version: str
    summary: str | None
    size_mb: float | None
    dependencies: dict | None  # name -> version range. None means unknown.
    maintainers: list
    organisation: str | None
    last_release: date | None
    is_deprecated: bool
    warnings: list
    size_unchanged: bool = False  # kept from the last run, not measured again
    keywords: list = field(default_factory=list)  # a new, empty list for each package


def read_keywords(text):
    """PyPI gives keywords as one string, split by commas or else by spaces."""
    text = text or ""
    words = text.split(",") if "," in text else text.split()
    return [word.strip() for word in words if word.strip()]


def read_dependencies(lines, has_wheel):
    """Dependencies a normal install always brings in, with their version ranges."""
    if lines is None:
        # With a wheel, PyPI's null means "none". Without one it may not know.
        return {} if has_wheel else None
    ranges = {}
    for line in lines:
        try:
            requirement = Requirement(line)
        except InvalidRequirement:
            continue
        # A "marker" is the condition after ";", such as sys_platform == "win32".
        if requirement.marker and not requirement.marker.evaluate(config.REFERENCE_SYSTEM):
            continue
        found = ranges.setdefault(canonicalize_name(requirement.name), set())
        if str(requirement.specifier):
            found.add(str(requirement.specifier))
    return {name: ",".join(sorted(found)) or None for name, found in ranges.items()}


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


def measure_size_mb(files, stats):
    """The unpacked size, or None if it cannot be measured."""
    wheel = choose_wheel(files)
    if wheel is None:
        return None
    # "Range" asks for only the end of the file. The start comes from the file size,
    # because PyPI rejects "the last 1 MB" of a file that is smaller than 1 MB.
    start = max(0, wheel["size"] - TAIL_BYTES)
    try:
        response = http.request(wheel["url"], stats, headers={"Range": f"bytes={start}-"})
    except http.FetchError:
        return None
    size = zip_unpacked_bytes(response.content)
    return None if size is None else round(size / MB, 3)


def is_deprecated(info, project_status):
    return bool(
        project_status in ("deprecated", "archived")
        or "Development Status :: 7 - Inactive" in info.get("classifiers", [])
        or info.get("yanked")
    )


def read_project_status(name, stats):
    accept = {"Accept": "application/vnd.pypi.simple.v1+json"}
    data = http.request(f"{config.PYPI_URL}/simple/{name}/", stats, headers=accept).json()
    return (data.get("project-status") or {}).get("status")


def fetch_package(name, stats, known=None):
    """Everything about one package, as PackageData.

    `known` is the (version, size) already stored. The size is not measured again
    if the version is the same and a size is stored.
    """
    data = http.request(f"{config.PYPI_URL}/pypi/{name}/json", stats).json()
    info, files = data["info"], data["urls"]
    ownership = data.get("ownership") or {}
    unchanged = known is not None and known[0] == info["version"] and known[1] is not None
    size = known[1] if unchanged else measure_size_mb(files, stats)
    has_wheel = any(f["packagetype"] == "bdist_wheel" for f in files)
    uploads = [f["upload_time"][:10] for f in files]
    return PackageData(
        name=canonicalize_name(name),
        version=info["version"],
        summary=info.get("summary") or None,
        size_mb=size,
        dependencies=read_dependencies(info.get("requires_dist"), has_wheel),
        maintainers=sorted({role["user"] for role in ownership.get("roles") or []}),
        organisation=ownership.get("organization"),
        last_release=date.fromisoformat(max(uploads)) if uploads else None,
        is_deprecated=is_deprecated(info, read_project_status(name, stats)),
        warnings=[] if size is not None else ["size not measured"],
        size_unchanged=unchanged,
        keywords=read_keywords(info.get("keywords")),
    )
