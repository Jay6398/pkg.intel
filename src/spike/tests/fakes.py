"""Stand-ins for web responses, so tests need no internet."""
import io
import json
import zipfile
from pathlib import Path

SAMPLES = Path(__file__).parent / "samples"


def sample(name):
    return json.loads((SAMPLES / name).read_text(encoding="utf-8"))


class FakeResponse:
    def __init__(self, status=200, data=None, content=b""):
        self.status_code = status
        self.content = content
        self._data = data

    def json(self):
        return self._data


def make_wheel(sizes, padding=0):
    """A small ZIP whose files have the given unpacked sizes."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        if padding:
            archive.writestr("padding", b"x" * padding)
        for number, size in enumerate(sizes):
            archive.writestr(f"file{number}", b"a" * size, zipfile.ZIP_DEFLATED)
    return buffer.getvalue()
