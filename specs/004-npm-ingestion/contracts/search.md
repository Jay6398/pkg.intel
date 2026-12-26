# `GET /search`

Changes to [the search contract](../../003-search/contracts/search.md).

| Parameter | Meaning |
|---|---|
| `q`, `limit` | As before |
| `ecosystem` | Optional: `pypi` or `npm` |

```json
{
  "query": "Python equivalent of express",
  "results": [
    {"ecosystem": "pypi", "name": "fastapi", "summary": "...", "size_mb": 1.0,
     "direct_dependency_count": 5, "closeness": 0.5}
  ],
  "left_out": ["express"],
  "unknown": [],
  "message": "Left out express because you asked for an alternative to it."
}
```

| Case | Answer |
|---|---|
| `ecosystem` is another value | 422, `{"error": "The ecosystem must be pypi or npm."}` |
| Setting and query language differ | The setting is used; `message` says the language in the query was ignored |
| The query is a name stored in both | Both come first, with closeness 1; the rest are ranked against both descriptions combined |
