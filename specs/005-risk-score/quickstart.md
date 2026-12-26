# Quickstart: check that it works

Needs the local database running and packages loaded
([data foundation step 2](../002-data-foundation/quickstart.md)). PowerShell, from the project root.

```powershell
.\.venv\Scripts\Activate.ps1
python -m src.jobs.setup_database      # adds the new columns
python -m pytest src/tests
python -m src.jobs.refresh_risk
```

**Expect**: every full package checked and scored, in under 5 minutes (SC-001, SC-003).

```powershell
python -m src.jobs.refresh_risk        # again
```

**Expect**: `New vulnerabilities: 0`, quicker because most trees are not asked again (SC-004).

```powershell
python -m src.jobs.score_risk          # under 30 seconds (SC-005)
python -m uvicorn src.api.app:app
Invoke-RestMethod "http://127.0.0.1:8000/search?query=web framework" | ConvertTo-Json -Depth 5
```

**Expect**: each result has a score, label and five reasons.

**By hand**

- Pick 10 packages, including any with vulnerabilities, and compare with `https://osv.dev/list?q=<name>` for the
  current version (SC-002). One issue can be listed there under two IDs.
- Read 20 scores with their reasons and accept them or note weights to tune (SC-006).
