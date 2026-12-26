import pytest

from src.search import names, query

def index(*stored):
    return names.build_index([("pypi", name) for name in stored])


def bare(named):
    return [name for _, name in named]


STORED = index("requests", "python-dateutil", "rich")


@pytest.mark.parametrize("asked", ["requests", "  Requests ", "python_dateutil", "Python.Dateutil"])
def test_a_stored_name_on_its_own(asked):
    parsed = query.parse(asked, STORED)
    assert parsed.kind == "name" and bare(parsed.named)[0] in ("requests", "python-dateutil")


@pytest.mark.parametrize("asked", ["library for HTTP requests", "flask", "rich text"])
def test_anything_else_is_plain_words(asked):
    parsed = query.parse(asked, STORED)
    assert (parsed.kind, parsed.named, parsed.unknown) == ("words", [], [])
    assert parsed.other_words == asked


KNOWN = index("requests", "python-dateutil", "rich", "pandas")


def parsed(asked):
    found = query.parse(asked, KNOWN)
    return found.kind, bare(found.named), found.unknown


@pytest.mark.parametrize("phrase", [
    "alternative to", "alternatives to", "equivalent of", "equivalent to", "instead of",
    "replacement for", "similar to", "like", "Alternative To",
])
def test_every_comparison_phrase(phrase):
    assert parsed(f"something {phrase} requests") == ("comparison", ["requests"], [])


@pytest.mark.parametrize("asked,named", [
    ("alternative to Python_DateUtil?", ["python-dateutil"]),
    ("alternative to the requests library", ["requests"]),
    ("alternative to requests and rich", ["requests", "rich"]),
    ("alternative to requests, rich or pandas", ["requests", "rich", "pandas"]),
    ("lightweight pandas alternative", ["pandas"]),
    ("a rich replacement", ["rich"]),
])
def test_stored_names_are_found(asked, named):
    assert parsed(asked) == ("comparison", named, [])


@pytest.mark.parametrize("asked,unknown", [
    ("alternative to express", ["express"]),
    ("alternative to express with middleware", ["express"]),
    ("alternative to express and koa", ["express", "koa"]),
])
def test_clear_unknown_names_are_reported(asked, unknown):
    assert parsed(asked) == ("comparison", [], unknown)


@pytest.mark.parametrize("asked", [
    "instead of writing SQL by hand",
    "alternative to express library",
    "something like express",
    "I would like requests caching",
    "I'd like rich output",
    "alternative to a spreadsheet",
    "library for HTTP requests",
])
def test_these_are_not_comparisons(asked):
    assert parsed(asked) == ("words", [], [])


def test_a_joining_word_is_not_a_second_name():
    assert parsed("alternative to requests and for windows") == (
        "comparison", ["requests"], []
    )


def test_keeps_the_other_words():
    found = query.parse("alternative to requests with async support", KNOWN)
    assert found.other_words == "with async support"
    assert query.parse("something similar to rich", KNOWN).other_words == ""


BOTH = names.build_index([("npm", "express"), ("pypi", "express"), ("npm", "@babel/core")])


@pytest.mark.parametrize("asked,kind", [
    ("@babel/core", "name"), ("alternative to @babel/core?", "comparison"),
    ("@babel/core alternative", "comparison"),
])
def test_scoped_names(asked, kind):
    found = query.parse(asked, BOTH)
    assert (found.kind, found.named) == (kind, [("npm", "@babel/core")])


def test_a_name_stored_in_both_ecosystems_names_both():
    found = query.parse("alternative to express", BOTH)
    assert sorted(found.named) == [("npm", "express"), ("pypi", "express")]
