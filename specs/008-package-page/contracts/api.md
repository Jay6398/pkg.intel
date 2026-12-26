# Contract: API

## GET /packages/{ecosystem}/{name} (new)

`{name}` may contain `/` (`@babel/core`). The name is matched exactly, then by the ecosystem's naming rules.

```json
{"ecosystem": "pypi", "name": "httpx", "loaded": true, "version": "1.0", "summary": "...",
 "size_mb": 0.3, "direct_dependency_count": 4, "last_release": "2026-11-26",
 "risk_score": 14, "risk_label": "low",
 "risk_reasons": [{"part": "maintainers", "points": 10, "max": 20, "text": "2 maintainers"}],
 "maintainers": [{"name": "...", "organisation": false}],
 "vulnerabilities_checked": true,
 "vulnerabilities": [{"id": "GHSA-...", "severity": "medium", "fixed_version": "2.0"}],
 "similar": [{"name": "...", "size_mb": 0.4, "direct_dependency_count": 2, "risk_score": 4,
              "risk_label": "low"}]}
```

| Case | Answer |
|---|---|
| Name not stored | 404, "This package is not tracked." |
| Ecosystem not pypi or npm | 422 |
| Database problem | 503, the same sentences as `/search` |

## GET /blast-radius/{ecosystem}/{name} (changed)

Adds `links`: `[{"from": "a", "to": "b"}]`, meaning `a` needs `b`, among the listed packages and this one.

## GET /graph/{ecosystem}/{name}

Unchanged.
