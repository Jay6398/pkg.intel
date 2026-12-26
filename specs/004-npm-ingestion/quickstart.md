# Quickstart: npm Packages

PowerShell, from the project root, with PostgreSQL running and `.env` filled in.

```powershell
.venv\Scripts\Activate.ps1
python -m pytest src
python -m src.jobs.build_package_list --ecosystem npm
python -m src.jobs.ingest --ecosystem npm --limit 10   # quick first look
python -m src.jobs.ingest                              # 100 of each
python -m src.jobs.ingest                              # again: counts must not change
python -m src.jobs.prepare_search
python -m src.jobs.check_search
python -m uvicorn src.api.app:app
```

In a second terminal:

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/search?q=HTTP client library" | ConvertTo-Json -Depth 4
Invoke-RestMethod "http://127.0.0.1:8000/search?q=Python equivalent of express"
Invoke-RestMethod "http://127.0.0.1:8000/search?q=date handling&ecosystem=npm"
```

Expect: both ecosystems in the first answer, only PyPI in the second, only npm in the third. See
[contracts/search.md](./contracts/search.md).
