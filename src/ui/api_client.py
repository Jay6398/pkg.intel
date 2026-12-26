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


def get(path, params, timeout):
    """Ask the API. Never raises."""
    try:
        response = requests.get(f"{api_url()}{path}", params=params, timeout=timeout)
    except requests.RequestException:  # its text holds the address, so it is not shown
        return Reply("unavailable", message=UNAVAILABLE)
    return read(response)


def search(query, ecosystem):
    """`ecosystem` is "pypi", "npm" or None for both."""
    params = {"q": query}
    if ecosystem:
        params["ecosystem"] = ecosystem
    return get("/search", params, config.SEARCH_TIMEOUT_SECONDS)


def status():
    """The date the data was last updated, such as "2026-12-26", or None if not known."""
    reply = get("/status", None, config.STATUS_TIMEOUT_SECONDS)
    return reply.data.get("data_updated") if reply.state == "ok" else None
