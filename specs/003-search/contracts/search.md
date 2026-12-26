# Contract: Search

## Endpoint

`GET /search?q=<query>&limit=<n>`

| Parameter | Rule |
|---|---|
| `q` | Required. 1 to 200 characters after trimming spaces |
| `limit` | Optional. 1 to 50, default 10 |

### Answer (200)

```json
{
  "query": "alternative to requests",
  "results": [
    {
      "name": "httpx",
      "summary": "The next generation HTTP client.",
      "size_mb": 0.4,
      "direct_dependency_count": 4,
      "closeness": 0.71
    }
  ],
  "left_out": ["requests"],
  "unknown": [],
  "message": "Left out requests because you asked for an alternative to it."
}
```

The numbers above are examples. `message` is `null` when there is nothing to explain. When several notes
apply, they are joined into one string with a space, in this order: left out, not known, no match. Besides the
"left out" note, the notes are:

- "No stored package matches this well." when `results` is empty.
- "<name> is not a stored package, so the search used your words." for an unknown name.

### Errors

Every error is `{"error": "<plain sentence>"}`.

| Status | When |
|---|---|
| 422 | `q` is missing, empty or over 200 characters, or `limit` is out of range |
| 503 | The database cannot be reached or has no tables; no package is prepared; the model cannot be loaded |
| 500 | Anything else: "Something went wrong while searching." |

No answer contains a password, a database address or internal error text.

## Commands

Run from the project root with `.venv` activated.

| Command | Does |
|---|---|
| `python -m src.jobs.prepare_search` | Prepares new and changed packages |
| `python -m src.jobs.check_search` | Runs the test queries and reports SC-001 to SC-005 |
| `python -m uvicorn src.api.app:app` | Starts the API on this computer only (port 8000) |

`prepare_search` prints one line per package prepared and ends with
`Prepared: N   Already up to date: N   Stubs skipped: N   Failed: N`. Exit code 0 unless it could not run or
every package it tried failed.

`check_search` prints each query's top results with closeness, then pass or fail for each criterion. Exit code
0 only if all pass.
