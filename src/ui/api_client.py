"""Calls the API and sorts out what went wrong. The page never sees an exception."""
import os
from dataclasses import dataclass
from urllib.parse import quote

import requests

from src import common, config

UNAVAILABLE = "Search is unavailable. Check that the API is running, then try again."
PACKAGE_UNAVAILABLE = "The service is unavailable. Check that the API is running, then try again."


@dataclass
class Reply:
    # "ok", "refused" (not accepted), "missing" (no such package) or "unavailable"
    state: str
    data: dict | None = None  # the API's answer when "ok"
    message: str | None = None  # a plain sentence otherwise


def api_url():
    """Read when asked, not at import, so a value in .env counts."""
    common.load_settings()
    return (os.environ.get("API_URL") or config.API_URL).rstrip("/")


def read(response, unavailable):
    """Turn a response into a Reply."""
    try:
        body = response.json()
    except ValueError:
        body = None
    if not isinstance(body, dict):
        return Reply("unavailable", message=unavailable)
    if response.status_code == 200:
        return Reply("ok", data=body)
    if not body.get("error"):  # not one of the API's own sentences
        return Reply("unavailable", message=unavailable)
    state = {422: "refused", 404: "missing"}.get(response.status_code, "unavailable")
    return Reply(state, message=body["error"])


def get(path, params, timeout, unavailable=UNAVAILABLE):
    """Ask the API. Never raises."""
    try:
        response = requests.get(f"{api_url()}{path}", params=params, timeout=timeout)
    except requests.RequestException:  # its text holds the address, so it is not shown
        return Reply("unavailable", message=unavailable)
    return read(response, unavailable)


def search(query, ecosystem):
    """`ecosystem` is "pypi", "npm" or None for both."""
    params = {"q": query}
    if ecosystem:
        params["ecosystem"] = ecosystem
    return get("/search", params, config.SEARCH_TIMEOUT_SECONDS)


def package(ecosystem, name):
    """Everything about one package. The name is encoded, so it stays one part of the address."""
    return get(f"/packages/{ecosystem}/{quote(name, safe='@/')}", None,
               config.SEARCH_TIMEOUT_SECONDS, PACKAGE_UNAVAILABLE)


def graph(ecosystem, name):
    """What the package needs, to 3 levels."""
    return get(f"/graph/{ecosystem}/{quote(name, safe='@/')}", None,
               config.SEARCH_TIMEOUT_SECONDS, PACKAGE_UNAVAILABLE)


def blast_radius(ecosystem, name):
    """Every stored package that needs this one."""
    return get(f"/blast-radius/{ecosystem}/{quote(name, safe='@/')}", None,
               config.SEARCH_TIMEOUT_SECONDS, PACKAGE_UNAVAILABLE)


def status():
    """The date the data was last updated, such as "2026-12-26", or None if not known."""
    reply = get("/status", None, config.STATUS_TIMEOUT_SECONDS)
    return reply.data.get("data_updated") if reply.state == "ok" else None
