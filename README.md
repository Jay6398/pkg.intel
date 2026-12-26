# Package Intelligence

Search PyPI and npm packages in plain English. See size, dependencies, a risk score, a dependency graph, and lighter or safer alternatives.

> Status: in development. The database and the PyPI loader work. Search, risk scores and screens are not built yet.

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

## Test

```powershell
python -m pytest src
```

## Run the app (not built yet)
The API and the screens come in later features.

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
