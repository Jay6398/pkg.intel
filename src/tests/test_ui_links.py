from urllib.parse import parse_qs

import pytest

from src.ui import links


def parts(link):
    assert link.startswith("?")
    return {key: values[0] for key, values in parse_qs(link[1:]).items()}


def test_a_package_address_keeps_the_search():
    assert parts(links.package_link("pypi", "httpx", "http client", "pypi")) == {
        "package": "pypi/httpx", "q": "http client", "ecosystem": "pypi"}
    assert parts(links.package_link("npm", "@babel/core")) == {"package": "npm/@babel/core"}


def test_back_link():
    assert parts(links.back_link("a & b", "npm")) == {"q": "a & b", "ecosystem": "npm"}
    assert links.back_link("", None) == "?"


@pytest.mark.parametrize("ecosystem,name", [
    ("pypi", "typing_extensions"), ("npm", "@types/node"), ("npm", "JSONStream")])
def test_good_names(ecosystem, name):
    assert links.parse_package(f"{ecosystem}/{name}") == (ecosystem, name)


@pytest.mark.parametrize("value", [
    "", "httpx", "rubygems/rails", "pypi/", "pypi/..", "pypi/../search", "npm/@a/../x",
    "pypi/a?b", "pypi/a#b", "pypi/a b", "pypi/a/b", "pypi/%2e%2e", "npm/" + "a" * 215, None])
def test_bad_names(value):
    assert links.parse_package(value) is None
