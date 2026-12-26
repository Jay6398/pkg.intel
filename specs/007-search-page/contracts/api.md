# Contract: API changes

## GET /search (changed)

Parameters are unchanged. Each result gains one field:

```json
{"ecosystem": "pypi", "name": "httpx", "summary": "...", "size_mb": 0.3,
 "direct_dependency_count": 4, "closeness": 0.61, "risk_score": 12, "risk_label": "low",
 "risk_reasons": [{"part": "staleness", "points": 0, "text": "Last release this month"}],
 "last_release": "2026-12-01"}
```

`last_release` is `null` when unknown.

## GET /status (new)

```json
{"data_updated": "2026-12-26"}
```

`data_updated` is `null` when either job has never finished with `success` or `partial`.

| Case | Answer |
|---|---|
| Database cannot be reached | 503, `{"error": "The database cannot be reached. Check that it is running."}` |
| Tables missing or old | 503, the same sentence `/search` gives |
