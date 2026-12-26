# Quickstart: Search Page

## Prerequisites

PostgreSQL running, packages loaded and prepared, risk checked (see the README).

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run

Two PowerShell windows, both in the project root:

```powershell
python -m uvicorn src.api.app:app      # window 1
python -m streamlit run src/ui/app.py  # window 2, opens http://localhost:8501
```

## Tests

```powershell
python -m pytest
```

## Check by hand

| Do this | Expect |
|---|---|
| Open the page | Dark, with the header date and no results |
| Search "HTTP client library" | Cards, best first |
| Open "Why this score" with the Tab and Enter keys | Every reason listed |
| Choose npm | Only npm cards |
| Search "alternative to requests" | A line saying `requests` was left out |
| Refresh | The same search runs again |
| Switch to light, refresh, then open the plain address in a new tab | Light each time, same cards after switching |
| Search "bake a chocolate cake" | No good match, no cards |
| Search 201 characters, via the address | The length rule |
| Stop window 1 and search | Search unavailable; the typed query stays |
| Narrow the window to 360px | One column, no sideways scrolling |
| Compare both themes with `docs/design/dark-search.png` and `light-search.png` | Matching layout for the parts in scope |

Time the queries in `data/test_queries.json`: 95% should show cards within 2 seconds.
