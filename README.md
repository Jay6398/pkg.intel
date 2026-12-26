# Package Intelligence

Search PyPI and npm packages in plain English. See size, dependencies, a risk score, a dependency graph, and lighter or safer alternatives.

> Status: in development. The database, the PyPI and npm loaders, the search endpoint, the risk scores, the dependency graph and blast radius endpoints, the search page and the package page work.

## What it does
- Semantic search: type "a lightweight alternative to pandas" and get ranked packages.
- Risk score from 0 to 100, built from vulnerabilities, maintainers, staleness, dependency depth and deprecation.
- Dependency graph with a "depended on by" view.
- Add a missing package by exact name. It is fetched live and stored.

## Requirements
- Windows, macOS or Linux
- Python 3.11 or newer
- Git
- PostgreSQL with pgvector (local for development; a free hosted database later)

## Setup (Windows PowerShell)

```powershell
git clone <your-repo-url>
cd package-intelligence
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks the activate script, run this once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## Configure
1. Copy `.env.example` to `.env`.
2. Create two empty databases, for example `package_intel` and `package_intel_test`.
3. Set `DATABASE_URL` to the first and `TEST_DATABASE_URL` to the second. The tests empty the second one, so its name must end in `_test`.

Never commit `.env`.

## Create the tables

```powershell
python -m src.jobs.setup_database
```

## Load packages

```powershell
python -m src.jobs.ingest --limit 10   # a quick try
python -m src.jobs.ingest              # the top 100
```

The names come from `data/packages.csv`. To rebuild that list, run `python -m src.jobs.build_package_list`. Running a load again updates packages without creating duplicates.

## Search

```powershell
python -m src.jobs.prepare_search      # makes new and changed packages searchable
python -m uvicorn src.api.app:app      # starts the API on this computer
```

Then open http://127.0.0.1:8000/docs to try queries, or call `http://127.0.0.1:8000/search?q=HTTP+client+library`.
The first preparation downloads the search model once. After loading more packages, run `prepare_search` again.

To judge search quality against the queries in `data/test_queries.json`:

```powershell
python -m src.jobs.check_search
```

## Risk scores

```powershell
python -m src.jobs.refresh_risk        # checks vulnerabilities and dependency trees, then scores
python -m src.jobs.score_risk          # scores again from stored data, without the internet
```

Search results show each score with its reasons. The weights and thresholds are in `src/risk/config.py`;
run `score_risk` after changing them.

## Dependency graph and blast radius

With the API running (see Search):

```powershell
Invoke-RestMethod http://127.0.0.1:8000/graph/pypi/requests | ConvertTo-Json -Depth 5
Invoke-RestMethod http://127.0.0.1:8000/blast-radius/pypi/idna | ConvertTo-Json -Depth 5
```

`/graph` lists what a package needs, to 3 levels. `/blast-radius` lists the stored packages that need it, directly or
indirectly. A package marked `not loaded` is known by name only, so its own dependencies are not shown. Scoped npm
names work as they are (`/graph/npm/@types/node`).

## Test

```powershell
python -m pytest src
```

## Search page

With packages loaded, prepared and checked (see above), use two PowerShell windows in the project root:

```powershell
python -m uvicorn src.api.app:app        # window 1: the API
python -m streamlit run src/ui/app.py    # window 2: the page, at http://localhost:8501
```

The page shows each match's size, dependencies, last release and risk score with its reasons, in a dark or light
theme. To point it at an API somewhere else, set `API_URL` in `.env`.

Choose a result's name to open its **package page**: the score part by part, the install command, open
vulnerabilities, maintainers, the dependency graph in both directions and up to 3 similar packages. A package page
has its own address, such as `http://localhost:8501/?package=pypi/requests`.

## Scheduled jobs (not built yet)
GitHub Actions runs the weekly ingest, daily vulnerability refresh, monthly package-list rebuild, and the biweekly cleanup. See `.github/workflows/`.

## Project docs
- `docs/Package-Intelligence-Project.md`: scope, architecture, data model, plan
- `docs/design.md`: visual design guide
- `specs/`: feature specs from Spec Kit

## Data sources
PyPI JSON API, npm registry, deps.dev, OSV.dev, GitHub API, top-pypi-packages, ecosystems data. All free.

## Limits
- Tracks about 1,500 top packages per ecosystem, plus packages added on demand.
- Not a full vulnerability scanner for your own project.
- Free database tiers have a size limit, so rarely used on-demand packages are cleaned up every two weeks.
