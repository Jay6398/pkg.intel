"""Matches a word to stored packages, by each ecosystem's own naming rules."""
from packaging.utils import canonicalize_name  # compares names the way PyPI does


def lookup_key(ecosystem, name):
    """What two spellings of one package have in common."""
    # PyPI treats ".", "-" and "_" as the same. npm only ignores capitals.
    return canonicalize_name(name) if ecosystem == "pypi" else name.lower()


def build_index(packages):
    """From (ecosystem, name) pairs to a table for `find`."""
    return {(ecosystem, lookup_key(ecosystem, name)): name for ecosystem, name in packages}


def find(index, word):
    """Every stored (ecosystem, name) the word means. The same word can mean two."""
    found = []
    for ecosystem in ("npm", "pypi"):
        name = index.get((ecosystem, lookup_key(ecosystem, word)))
        if name is not None:
            found.append((ecosystem, name))
    return found
