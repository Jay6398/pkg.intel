"""Stand-ins for web responses and fetched packages, so tests need no internet."""
import io
import json
import zipfile
from datetime import date
from pathlib import Path

from src.fetchers import http, pypi

SAMPLES = Path(__file__).parent / "samples"


def sample(name):
    return json.loads((SAMPLES / name).read_text(encoding="utf-8"))


class FakeResponse:
    def __init__(self, status=200, data=None, content=b"", headers=None):
        self.status_code = status
        self.content = content
        self.headers = headers or {}
        self._data = data

    def json(self):
        return self._data


def serve(monkeypatch, answers):
    """Answer each request from a URL -> response (or list of responses) table."""
    calls, waits = [], []

    def fake_get(url, **options):
        calls.append((url, options))
        answer = answers[url]
        if isinstance(answer, list):
            answer = answer.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(
        http.requests.Session, "get", lambda self, url, **options: fake_get(url, **options)
    )
    monkeypatch.setattr(http.time, "sleep", waits.append)
    return calls, waits


def make_wheel(*sizes):
    """A small ZIP whose files have the given unpacked sizes."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for number, size in enumerate(sizes):
            archive.writestr(f"file{number}", b"a" * size, zipfile.ZIP_DEFLATED)
    return buffer.getvalue()


def package(name="rich", **changes):
    values = {
        "name": name, "version": "1.0", "summary": "s", "size_mb": 1.5, "dependencies": {},
        "maintainers": ["ann"], "organisation": None, "last_release": date(2026, 1, 1),
        "is_deprecated": False, "warnings": [],
    }
    return pypi.PackageData(**{**values, **changes})
