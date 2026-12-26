import pytest

from src.search import language


@pytest.mark.parametrize("asked,ecosystem,rest", [
    ("Python equivalent of express", "pypi", "equivalent of express"),
    ("JavaScript alternative to pytest", "npm", "alternative to pytest"),
    ("JavaScript version of requests", "npm", "version of requests"),
    ("a Node package for colours", "npm", "a package for colours"),
    ("node.js library to parse dates", "npm", "library to parse dates"),
    ("web framework in Python", "pypi", "web framework"),
    ("web framework for Node", "npm", "web framework"),
    ("HTTP client for python, with retries", "pypi", "HTTP client, with retries"),
    ("HTTP client in JS with retries", "npm", "HTTP client with retries"),
    ("parser for JavaScript?", "npm", "parser?"),  # accepted exception in FR-014
])
def test_clear_wording_names_an_ecosystem(asked, ecosystem, rest):
    assert language.read(asked) == (ecosystem, rest)


@pytest.mark.parametrize("asked", [
    "JavaScript parser", "formatter for Python files", "parse python code", "vue.js library",
    "node", "express", "in nodes of a graph",
])
def test_a_word_that_only_describes_the_task_does_not_limit(asked):
    assert language.read(asked) == (None, asked)


@pytest.mark.parametrize("asked", ["HTTP client in Python or Node", "Python or JavaScript library"])
def test_two_languages_search_both(asked):
    assert language.read(asked)[0] is None


def test_a_query_that_is_only_wording_is_kept():
    assert language.read("in Python") == ("pypi", "in Python")
