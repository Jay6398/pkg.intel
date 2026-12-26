import pytest

from src.search import names

INDEX = names.build_index([
    ("pypi", "python-dateutil"), ("pypi", "requests"), ("npm", "requests"),
    ("npm", "lodash.debounce"), ("npm", "JSONStream"), ("npm", "@babel/core"),
])


@pytest.mark.parametrize("word,found", [
    ("Python_DateUtil", [("pypi", "python-dateutil")]),
    ("Requests", [("npm", "requests"), ("pypi", "requests")]),
    ("lodash.debounce", [("npm", "lodash.debounce")]),
    ("lodash-debounce", []),  # a different package on npm
    ("jsonstream", [("npm", "JSONStream")]),
    ("@Babel/Core", [("npm", "@babel/core")]),
    ("babel/core", []),
    ("flask", []),
])
def test_each_ecosystem_matches_by_its_own_rule(word, found):
    assert sorted(names.find(INDEX, word)) == found
