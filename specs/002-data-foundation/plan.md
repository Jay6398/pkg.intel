# Implementation Plan: Data Foundation

**Branch**: `003-data-foundation` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

## Summary

Create every table of the project's data model with one recorded migration, then load the most popular PyPI
packages into them. Three commands: set up the database, refresh the package list, load packages. Reasons for
the choices are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 in `.venv` (the project allows 3.11 or newer)

**Primary Dependencies**:

| Library | What it does here |
|---|---|
| `SQLAlchemy`, `psycopg` | Describe the tables as Python classes and talk to Postgres |
| `alembic` | Keeps each table change as a script that can be run again |
| `pgvector` | Lets SQLAlchemy use the embedding column |
| `numpy` | Needed by `pgvector`; pinned so repeat installs match |
| `requests` | Fetches from PyPI and the ranked list |
| `packaging` | Reads dependency lines and normalises package names |
| `python-dotenv`, `truststore` | Read `.env`, and trust the same certificates as Windows |
| `pytest` | Runs the tests |

**Storage**: Local PostgreSQL 16 with pgvector. Development database `package_intel`, test database
`package_intel_test`. Package list in `data/packages.csv`.

**Testing**: pytest. Saved sample responses for the sources; the test database for stored data.

**Target Platform**: Windows 11, PowerShell

**Project Type**: Command-line jobs and library modules

**Performance Goals**: 100 packages loaded in under 10 minutes

**Constraints**: Free tools only. Normal tests use no internet. The password is never printed.

**Scale/Scope**: 100 packages by default, up to 1,500 names in the list, about 9 tables

## Constitution Check

*Checked before research and again after design. Result: pass, with two recorded exceptions.*

| Principle | Result | How the plan meets it |
|---|---|---|
| I. Simple Python | Exception 2 | Small functions, a reason for every library |
| II. Modular | Pass | `fetchers`, `db` and `jobs`; settings in one `config.py` |
| III. Tested | Pass | A test file for each module |
| IV. Database first | Pass | Repeatable loading; tables only through Alembic |
| V. Secrets and deletion | Exception 1 | Addresses in `.env`; `.env.example` lists them |
| VI. Design system | Not applicable | No screens |
| VII. One feature at a time | Pass | The spike is complete and recorded |
| Free tools only | Pass | All libraries and sources are free |

## Project Structure

### Documentation (this feature)

```text
specs/002-data-foundation/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/commands.md
├── checklists/requirements.md
└── tasks.md                  # created later by /speckit-tasks
```

### Source Code (repository root)

```text
alembic.ini                   # tells Alembic where the migrations are
requirements.txt              # exact versions for the app
data/packages.csv             # ranked package names, committed
src/
├── config.py                 # addresses of sources, limits, defaults
├── common.py                 # .env, certificates, safe error messages
├── db/
│   ├── models.py             # the tables as Python classes
│   ├── session.py            # connecting
│   ├── store.py              # saving one package and its links
│   └── migrations/           # Alembic scripts
├── fetchers/
│   ├── http.py               # polite requests with retries
│   ├── pypi.py               # one package from PyPI
│   └── top_packages.py       # the public ranked list
├── jobs/
│   ├── setup_database.py
│   ├── build_package_list.py
│   └── ingest.py
└── tests/                    # test_*.py and samples/
```

**Structure Decision**: All new code is under `src/`. `src/spike/` stays untouched and nothing imports it.
`jobs` holds the commands that section 12 of the project document later schedules.

## How the parts fit together

1. `setup_database` runs the Alembic migrations.
2. `build_package_list` calls `fetchers.top_packages` and writes `data/packages.csv`.
3. `ingest` reads the list, and for each name calls `fetchers.pypi`, then `db.store` in one transaction.
4. After the last package, `ingest` recounts dependents and closes the run record.

`fetchers` never touch the database, and `db` never calls the internet.

## Decisions to record in the project document

Constitution workflow rule 7 requires these changes to section 8, to be made during implementation:

1. A vulnerability is unique per **package and OSV ID**, not per OSV ID alone. One advisory can affect
   several packages.
2. `maintainer` gets `is_organisation`, so an owning organisation is not counted as one person.
3. A stub has no `source` until it is loaded in full.

## Complexity Tracking

| Exception | Why Needed | Simpler or Stricter Option Rejected Because |
|-----------|------------|---------------------------------------------|
| 1. The loader removes a package's old dependency and maintainer links with no dry run | They must match the source after a reload (FR-012). They are rebuilt in the same transaction | A dry run would not protect anything that cannot be fetched again |
| 2. `upgrade()` in the first migration is longer than 50 lines | It is one flat list of table definitions that Alembic generates | Splitting it by hand would make it harder to compare with what Alembic generates |
