"""What every fetcher returns, whichever ecosystem it reads."""
from dataclasses import dataclass, field
from datetime import date


@dataclass
class PackageData:
    """What is stored about one package."""

    ecosystem: str  # "pypi" or "npm"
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
    weekly_downloads: int | None = None  # None means unknown


def read_keywords(text):
    """Keywords given as one string, split by commas or else by spaces."""
    text = text or ""
    words = text.split(",") if "," in text else text.split()
    return [word.strip() for word in words if word.strip()]
