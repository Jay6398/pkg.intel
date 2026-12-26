"""Every weight and threshold of the risk score. Change them here, then run score_risk."""

# The most points each part can add. Together they make 100.
WEIGHTS = {
    "vulnerabilities": 35, "maintainers": 20, "staleness": 20, "depth": 15, "deprecation": 10,
}

# Points for each open vulnerability, added up and capped at the weight above.
SEVERITY_POINTS = {"critical": 35, "high": 25, "medium": 15, "low": 5, "unknown": 15}
# The lowest score a package can have while such a vulnerability is open.
MINIMUM_SCORES = {"critical": 67, "high": 34}

# How much of the maintainer points apply, by number of maintainers. More than listed: none.
MAINTAINER_RISK = {1: 1.0, 2: 0.5}

FRESH_DAYS = 365  # no staleness up to here
STALE_DAYS = 3 * 365  # full staleness from here

MAX_TREE_PACKAGES = 50  # this many packages pulled in, or more, is the full risk
MAX_TREE_LEVELS = 5  # the same for levels

# Labels: below MEDIUM_FROM is low.
MEDIUM_FROM = 34
HIGH_FROM = 67
