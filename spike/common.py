"""Shared helpers: settings, check results, printing and saved data."""
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import truststore
from dotenv import load_dotenv

SPIKE_DIR = Path(__file__).parent
ROOT_DIR = SPIKE_DIR.parent
DATA_PATH = SPIKE_DIR / "data" / "packages.json"


class MissingDataError(Exception):
    """Raised when a check needs package data that has not been collected."""


@dataclass
class CheckResult:
    """The outcome of one check. A dataclass is a class that only holds values."""

    name: str
    passed: bool
    measurements: dict = field(default_factory=dict)
    warnings: list = field(default_factory=list)
    problem: str = ""
    fallback: str = ""


def setup():
    """Call once at the start of every command."""
    load_dotenv(ROOT_DIR / ".env")
    # Antivirus software re-signs web traffic. This makes Python trust what Windows trusts.
    truststore.inject_into_ssl()


def format_result(result):
    """Text for one result. The last line is always PASS or FAIL."""
    lines = [f"  {key}: {value}" for key, value in result.measurements.items()]
    lines += [f"  Warning: {warning}" for warning in result.warnings]
    if result.problem:
        lines.append(f"  Problem: {result.problem}")
    if result.fallback:
        lines.append(f"  Next step: {result.fallback}")
    word = "PASS" if result.passed else "FAIL"
    lines.append(f"{word}  {result.name}")
    return "\n".join(lines)


def save_data(data, path=DATA_PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Write a temporary file first, so a crash cannot leave half a file behind.
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temporary.replace(path)


def load_data(path=DATA_PATH):
    if not path.exists():
        raise MissingDataError(
            "No saved package data. Run `python -m spike.check_data` first."
        )
    return json.loads(path.read_text(encoding="utf-8"))


def hide_passwords(text):
    """Remove database addresses and passwords from an error message."""
    text = re.sub(r"[\w+]+://\S*@\S*", "<database address>", text)
    return re.sub(r"password=\S+", "password=***", text)
