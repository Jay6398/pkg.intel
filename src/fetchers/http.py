"""Polite web requests with retries. Every outside call goes through here."""
import time

import requests

from src import config


class FetchError(Exception):
    """A request that failed for good, or an answer that cannot be used."""


class NotFound(FetchError):
    """The source answered that it has no such thing."""


def new_stats():
    """What the requests of one run share: counters and the open connection."""
    # A "Session" keeps the connection to a server open, so the next request is quicker.
    return {"rate_limited": [], "session": requests.Session()}


def retry_after_seconds(response):
    """How long the source asked us to wait, capped. 0 if it did not say."""
    value = response.headers.get("Retry-After", "")
    return min(int(value), config.MAX_RETRY_AFTER_SECONDS) if value.isdigit() else 0


def send(url, stats, headers, json):
    """One try: POST when there is a JSON body to send, else GET."""
    options = {"headers": headers, "timeout": config.TIMEOUT_SECONDS}
    if json is None:
        return stats["session"].get(url, **options)
    return stats["session"].post(url, json=json, **options)


def request(url, stats, headers=None, json=None):
    """Ask one address, pausing first and retrying a few times."""
    headers = {"User-Agent": config.USER_AGENT, **(headers or {})}
    reason, asked_to_wait = "", 0
    for attempt in range(config.TRIES):
        # Wait longer before each retry, or as long as the source asked.
        time.sleep(max(config.PAUSE_SECONDS + attempt * 2, asked_to_wait))
        try:
            response = send(url, stats, headers, json)
        except requests.RequestException as error:
            reason = f"could not connect ({type(error).__name__})"
            continue
        if response.status_code in (200, 206):
            return response
        if response.status_code == 404:
            raise NotFound(f"not found: {url}")
        if response.status_code == 429:
            stats["rate_limited"].append(url)
            asked_to_wait = retry_after_seconds(response)
        reason = f"HTTP {response.status_code}"
        if response.status_code != 429 and response.status_code < 500:
            break
    raise FetchError(f"{reason}: {url}")
