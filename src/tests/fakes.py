"""Stand-ins for web responses and fetched packages, so tests need no internet."""
import io
import json
import zipfile
from datetime import date
from pathlib import Path

from sqlalchemy import update

from src.db import models, store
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

    for method in ("GET", "POST"):
        monkeypatch.setattr(
            http.requests.Session, method.lower(),
            lambda self, url, method=method, **options: fake_get(url, method=method, **options)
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
        "ecosystem": "pypi", "name": name, "version": "1.0", "summary": "s", "size_mb": 1.5, "dependencies": {},
        "maintainers": ["ann"], "organisation": None, "last_release": date(2026, 1, 1),
        "is_deprecated": False, "warnings": [],
    }
    return pypi.PackageData(**{**values, **changes})


def vector(*numbers):
    """A full-length embedding that starts with the given numbers."""
    return [float(n) for n in numbers] + [0.0] * (models.VECTOR_LENGTH - len(numbers))


class FakeModel:
    """Gives each text the vector of the first key found in it. Remembers the texts."""

    def __init__(self, vectors=None, fails_on=None):
        self.vectors = vectors or {}
        self.fails_on = fails_on
        self.texts = []

    def encode(self, texts):
        if self.fails_on and any(self.fails_on in item for item in texts):
            raise RuntimeError("cannot embed this")
        self.texts += texts
        return [self.vector_for(item) for item in texts]

    def vector_for(self, item):
        found = [numbers for key, numbers in self.vectors.items() if key in item]
        return vector(*(found[0] if found else (0, 0, 1)))


def store_package(engine, name, numbers=None, **changes):
    """Save a package. With `numbers`, also give it that embedding."""
    store.save_package(engine, package(name, **changes))
    if numbers is None:
        return
    with engine.begin() as connection:
        connection.execute(
            update(models.Package)
            .where(models.Package.name == name,
                   models.Package.ecosystem == changes.get("ecosystem", "pypi"))
            .values(embedding=vector(*numbers), embedded_from="test")
        )


def store_links(engine, links, ecosystem="pypi"):
    """Store {name: [names it needs]}. A name that only appears in a list becomes a stub.

    A value of None stands for a package whose dependency list is not published.
    """
    for name, needs in links.items():
        wanted = None if needs is None else {other: "" for other in needs}
        store.save_package(engine, package(name, ecosystem=ecosystem, dependencies=wanted))
