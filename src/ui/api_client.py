"""Calls the API and sorts out what went wrong. The page never sees an exception."""
import os
from dataclasses import dataclass

import requests

from src import common, config

UNAVAILABLE = "Search is unavailable. Check that the API is running, then try again."


@dataclass
class Reply:
    state: str  # "ok", "refused" (the query was not accepted) or "unavailable"
    data: dict | None = None  # the API's answer when "ok"
    message: str | None = None  # a plain sentence otherwise


def api_url():
    """Read when asked, not at import, so a value in .env counts."""
    common.load_settings()
    return (os.environ.get("API_URL") or config.API_URL).rstrip("/")


def read(response):
    """Turn a response into a Reply."""
    try:
        body = response.json()
    except ValueError:
        body = None
    if not isinstance(body, dict):
        return Reply("unavailable", message=UNAVAILABLE)
    if response.status_code == 200:
        return Reply("ok", data=body)
    state = "refused" if response.status_code == 422 else "unavailable"
    return Reply(state, message=body.get("error") or UNAVAILABLE)


def search(query, ecosystem):
    """`ecosystem` is "pypi", "npm" or None for both."""
    params = {"q": query}
    if ecosystem:
        params["ecosystem"] = ecosystem
    try:
        response = requests.get(f"{api_url()}/search", params=params,
                                timeout=config.SEARCH_TIMEOUT_SECONDS)
    except requests.RequestException:  # its text holds the address, so it is not shown
        return Reply("unavailable", message=UNAVAILABLE)
    return read(response)
