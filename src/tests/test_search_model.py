import sys
from types import SimpleNamespace

import pytest

from src.search import model


def fake_library(monkeypatch, create):
    """Stand in for sentence_transformers, so no real model is loaded."""
    library = SimpleNamespace(SentenceTransformer=create)
    monkeypatch.setitem(sys.modules, "sentence_transformers", library)


def test_uses_the_local_copy_first(monkeypatch):
    calls = []
    fake_library(monkeypatch, lambda name, **options: calls.append(options) or "model")
    assert model.load_model() == "model"
    assert [options["local_files_only"] for options in calls] == [True]


def test_downloads_when_there_is_no_local_copy(monkeypatch):
    def create(name, local_files_only, **options):
        if local_files_only:
            raise OSError("not here")
        return "downloaded"

    fake_library(monkeypatch, create)
    assert model.load_model() == "downloaded"


def test_says_when_the_model_cannot_be_loaded(monkeypatch):
    def create(name, **options):
        raise OSError("no network")

    fake_library(monkeypatch, create)
    with pytest.raises(model.ModelError, match="search model could not be loaded"):
        model.load_model()


def test_embed_returns_plain_lists():
    fake = SimpleNamespace(encode=lambda texts: [(1, 2) for _ in texts])
    assert model.embed(fake, ["a", "b"]) == [[1.0, 2.0], [1.0, 2.0]]
