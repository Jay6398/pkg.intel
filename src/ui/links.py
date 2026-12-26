"""Page addresses, and checking the package name an address asks for."""
import re
from urllib.parse import urlencode

from src import config

# Letters, digits and . _ ~ - with an optional "@scope/". Nothing else can reach the API's address.
NAME = re.compile(r"(@[a-z0-9~-][a-z0-9._~-]*/)?[a-z0-9~-][a-z0-9._~-]*", re.IGNORECASE)
MAX_NAME_LENGTH = 214


def address(values):
    """"?a=1&b=2" from the values that are not empty."""
    return "?" + urlencode({key: value for key, value in values.items() if value})


def package_link(ecosystem, name, query="", chip=None):
    """`query` and `chip` are the search to come back to."""
    return address({"package": f"{ecosystem}/{name}", "q": query, "ecosystem": chip})


def back_link(query, chip):
    return address({"q": query, "ecosystem": chip})


def parse_package(value):
    """(ecosystem, name) from "pypi/httpx", or None if it is not safe to use."""
    ecosystem, _, name = (value or "").partition("/")
    safe = (ecosystem in config.ECOSYSTEMS and len(name) <= MAX_NAME_LENGTH
            and ".." not in name and NAME.fullmatch(name))
    return (ecosystem, name) if safe else None
