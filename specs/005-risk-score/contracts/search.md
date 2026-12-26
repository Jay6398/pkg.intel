# Search results: added fields

`GET /search` keeps its parameters. Each result gains:

```json
{
  "risk_score": 40,
  "risk_label": "medium",
  "risk_reasons": [
    {"part": "maintainers", "points": 20, "text": "One maintainer"}
  ]
}
```

A package not yet scored has `"risk_score": null`, `"risk_label": "not scored"` and an empty list.
The order of results does not depend on risk.
