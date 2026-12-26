# Graph endpoints

The name may contain `/` (`/graph/npm/@types/node`). Neither call changes anything.

## `GET /graph/{ecosystem}/{name}`

```json
{
  "ecosystem": "pypi",
  "root": "requests",
  "max_levels": 3,
  "truncated": false,
  "nodes": [
    {"name": "requests", "version": "2.34.2", "level": 0, "dependencies": "known",
     "risk_score": 8, "risk_label": "low", "risk_reasons": []},
    {"name": "idna", "version": "3.15", "level": 1, "dependencies": "known",
     "risk_score": 20, "risk_label": "low", "risk_reasons": []}
  ],
  "links": [{"from": "requests", "to": "idna"}]
}
```

`risk_reasons` holds the same entries as in search results (shortened here).

## `GET /blast-radius/{ecosystem}/{name}`

```json
{
  "ecosystem": "pypi",
  "package": {"name": "idna", "version": "3.15", "dependencies": "known",
              "risk_score": 20, "risk_label": "low", "risk_reasons": []},
  "total": 11,
  "direct": 6,
  "packages": [
    {"name": "httpx", "version": "0.28.1", "distance": 1, "dependencies": "known",
     "risk_score": 25, "risk_label": "low", "risk_reasons": []}
  ],
  "note": "Counts only the packages stored in this app."
}
```

The values above are examples.

## Errors

| Status | When | `error` |
|---|---|---|
| 422 | Unknown ecosystem | The ecosystem must be pypi or npm. |
| 404 | Name not stored | This package is not tracked. |
| 503 | Database unreachable or out of date | As for search |
| 500 | Anything else | Something went wrong. |

The 500 sentence was "Something went wrong while searching."; it now serves every endpoint.
