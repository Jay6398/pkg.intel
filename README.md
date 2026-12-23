# Package Intelligence

Search PyPI and npm packages in plain English. See size, dependencies, a risk score, a dependency graph, and lighter or safer alternatives.

> Status: in development. Commands below describe the intended setup and may change as milestones land.

## What it does
- Semantic search: type "a lightweight alternative to pandas" and get ranked packages.
- Risk score from 0 to 100, built from vulnerabilities, maintainers, staleness, dependency depth and deprecation.
- Dependency graph with a "depended on by" view.
- Add a missing package by exact name. It is fetched live and stored.

## Requirements
- Windows, macOS or Linux
- Python 3.11 or newer
- Git
- A free Supabase project (Postgres with pgvector)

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
2. In Supabase, open the SQL editor and run:
   ```sql
   create extension if not exists vector;
   ```
3. Paste your Supabase connection string into `.env` as `DATABASE_URL`.
4. Add a GitHub token as `GITHUB_TOKEN` (read-only, public data).

Never commit `.env`.

## Create the tables

```powershell
alembic upgrade head
```

## Load starter data

```powershell
python -m app.jobs.ingest --limit 50
```

Start with 50 packages to test, then raise the limit.

## Run

```powershell
uvicorn app.api.main:app --reload
streamlit run app/ui/main.py
```

The API runs at http://localhost:8000 and the UI at http://localhost:8501.

## Test

```powershell
pytest
```

## Scheduled jobs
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
