# Commands

## `python -m src.jobs.refresh_risk`

Checks vulnerabilities and dependency trees, then scores every full package. Uses the internet.

```text
Checking 200 packages for vulnerabilities...
[  3/200] pypi jinja2                       2 open (highest: high)
Reading dependency trees for 200 packages...
[ 41/200] npm  express                      71 packages, 8 levels
----
Checked: 200   Failed: 0   New vulnerabilities: 4   Scored: 200
Dependency list not published: 2 (pypi: name-a, name-b)
```

Only packages with vulnerabilities get a line in the first part. Exit code 0 if anything was checked, else 1 with
`Problem:` and `Next step:` lines, as the other commands do.

## `python -m src.jobs.score_risk`

Rescores from stored data. No internet.

```text
Scored: 200   High: 3   Medium: 41   Low: 156
```

## Reasons

One per part, with the points it added:

```text
Vulnerabilities  35  1 critical open vulnerability
Maintainers      20  One maintainer
Staleness         0  Last release 3 months ago
Depth             5  12 packages in the tree, 2 levels
Deprecation       0  Not deprecated
```

Unknown parts read like `Staleness: unknown (no release date published), left out`, with no points. When a
severity minimum raised the score, the vulnerability reason ends with `; score raised to the minimum of 67`.
An unknown severity adds `(severity unknown, counted as medium)`.

A tree from an earlier version ends the depth reason with `(from version 2.8.0)`.

When a part is unknown, the other parts' points are scaled up, so the points always add up to the score
(before any minimum, apart from rounding).
