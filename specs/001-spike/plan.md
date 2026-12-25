# Implementation Plan: Feasibility Spike

**Branch**: `001-spike` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

## Summary

Four small checks tell the developer whether Package Intelligence can be built as designed: package
data, search quality, database and memory. Each check is one Python file that prints PASS or FAIL. One
command runs them all and writes `src/spike/RESULTS.md`. The reasons behind the technical choices are in
[research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 in `.venv` (the project allows 3.11 or newer)

**Primary Dependencies**:

| Library | What it does here |
|---|---|
| `requests` | Fetches data from PyPI, npm and OSV |
| `numpy` | Compares embeddings (arithmetic on lists of numbers) |
| `packaging` | Reads Python dependency lines such as `tzdata; sys_platform == "win32"` |
| `sentence-transformers` | Turns text into lists of numbers (embeddings) that can be compared |
| `SQLAlchemy`, `psycopg`, `pgvector` | Talk to Postgres and store embeddings |
| `python-dotenv` | Reads settings from `.env` |
| `truststore` | Lets Python trust the same certificates as Windows |
| `psutil` | Measures memory |
| `pytest` | Runs the tests |

**Storage**: Local PostgreSQL 16 with pgvector, in a separate schema called `spike`. Collected package
data is saved in `src/spike/data/packages.json`.

**Testing**: pytest, with saved sample responses. No internet or database is needed.

**Target Platform**: Windows 11, PowerShell

**Project Type**: Command-line scripts (throwaway)

**Performance Goals**: Full run under 10 minutes, one similarity search under 1 second

**Constraints**: Peak model memory under 1,024 MB. Certificate checks stay on. Large downloads go to D:.

**Scale/Scope**: 40 packages, 5 queries, 4 checks

## Constitution Check

*Checked before research and again after design. Result: pass, with three recorded exceptions.*

| Principle | Result | How the plan meets it |
|---|---|---|
| I. Simple Python | Pass | One file per check, small functions, a reason for every library |
| II. Modular | Exception 1 | All outside calls are in `fetchers.py`; rules and limits are in `config.py` |
| III. Tested | Pass | A test file for each module, using saved responses |
| IV. Database first | Exception 2 | Loading is repeatable; no user-triggered calls exist here |
| V. Secrets and deletion | Exception 3 | Address read from `.env`, password never printed, cleanup previews by default |
| VI. Design system | Not applicable | No screens |
| VII. Prove it first | Pass | This is the spike |
| Free tools only | Pass | All libraries, sources and the model are free |

## Project Structure

### Documentation (this feature)

```text
specs/001-src/spike/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── commands.md
├── checklists/
│   └── requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
src/spike/
├── __init__.py
├── requirements.txt     # exact versions, used only by the spike
├── config.py            # package list, queries, expected answers, limits, fallbacks
├── common.py            # settings, certificates, check result, printing, saved data
├── fetchers.py          # every call to PyPI, npm and OSV
├── embeddings.py        # loads the model, turns packages and queries into embeddings
├── check_data.py        # check 1: package data
├── check_search.py      # check 2: search quality
├── check_database.py    # check 3: database
├── check_memory.py      # check 4: memory
├── cleanup.py           # previews or deletes the spike schema
├── run_all.py           # runs all checks and writes RESULTS.md
├── data/
│   └── packages.json    # created by check 1, not committed
├── RESULTS.md           # created by run_all, committed
└── tests/
    ├── samples/         # small saved responses from PyPI, npm and OSV
    └── test_*.py        # one per module
```

**Structure Decision**: Everything stays in `src/spike/` so it can be removed in one step later. The final
app will use its own folders and will not import from `src/spike/`.

## How the parts fit together

1. `check_data` calls `fetchers`, reports missing fields, and saves `packages.json`.
2. `check_search` reads `packages.json`, uses `embeddings`, and compares results with the expected
   answers in `config`.
3. `check_database` reads `packages.json`, stores packages with embeddings in the `spike` schema, and
   times one search.
4. `check_memory` starts a separate Python process that loads the model, and reads its peak memory.
5. `run_all` runs 1 to 4 in that order, continues after a failure, and writes `RESULTS.md`.

Each check separates **doing** (network, model, database) from **judging** (a small function that takes
numbers and returns PASS or FAIL). The tests cover the judging part.

## Complexity Tracking

| Exception | Why Needed | Simpler or Stricter Option Rejected Because |
|-----------|------------|---------------------------------------------|
| 1. Flat files in `src/spike/` instead of the `fetchers`, `db`, `search` module folders | Throwaway code that must be easy to run and delete | Building the final folders now would be guesswork before the spike has results |
| 2. The `spike` table is created directly, without Alembic | It is temporary and must not appear in the real migration history | An Alembic setup for one throwaway table would have to be undone in feature 2 |
| 3. The database check removes outdated rows from `spike.sample_package` with no dry run | The table is a copy of the saved data, so a repeat run must give the same result (FR-013). Every row can be rebuilt by running the check | A dry-run option would add a step to every check and protect nothing that cannot be rebuilt |
