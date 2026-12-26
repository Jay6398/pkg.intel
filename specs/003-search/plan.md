# Implementation Plan: Plain-English Search

**Branch**: `004-search` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

## Summary

Turn each fully stored package into an embedding (a list of numbers that stands for its meaning), then answer
a query by finding the closest ones in Postgres. A small parser spots comparison queries and names, so the
named package is left out. Two new commands (prepare, check) and one endpoint, `GET /search`. Reasons for the
choices are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 in `.venv`

**Primary Dependencies** (new ones added to `requirements.txt`):

| Library | What it does here |
|---|---|
| `sentence-transformers` 6.3.0 (with `torch` 2.15.0, `transformers` 5.26.0) | Runs the search model on this computer |
| `fastapi` 0.168.0 | Defines the web endpoint and checks its inputs |
| `uvicorn` 0.56.0 | The small web server that runs the FastAPI app |
| `httpx2` | Lets the tests call the endpoint without starting a server |

**Storage**: The existing local PostgreSQL with pgvector. One migration adds two columns.

**Testing**: pytest with the test database and a fake model, so tests need no download and no internet.

**Target Platform**: Windows 11, PowerShell

**Project Type**: Web API and command-line jobs

**Performance Goals**: 95% of queries under 1 second; 100 packages prepared in under 5 minutes

**Constraints**: Free tools only. Searching reads only the database. The password is never shown.

**Scale/Scope**: 100 stored packages (and 2 stubs) today, up to about 3,000 later

## Constitution Check

*Checked before research and again after design. Result: pass.*

| Principle | Result | How the plan meets it |
|---|---|---|
| I. Simple Python | Pass | Small functions; a reason for every new library; no search index yet |
| II. Modular | Pass | `search` for meaning and parsing, `db` for queries, `api` for the endpoint, `jobs` for commands |
| III. Tested | Pass | A test file for each new module |
| IV. Database first | Pass | Search reads only the database; new columns come through Alembic |
| V. Secrets and deletion | Pass | Error answers are fixed sentences; nothing is deleted |
| VI. Design system | Not applicable | No screens |
| VII. One feature at a time | Pass | Data foundation is merged; the spike's comparison-query finding is handled here |
| Free tools only | Pass | All libraries and the model are free |

## Project Structure

### Documentation (this feature)

```text
specs/003-search/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/search.md
├── checklists/requirements.md
└── tasks.md                  # created later by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`, changed files `~`.

```text
requirements.txt              ~ the new libraries
data/test_queries.json        + queries with expected answers (FR-014)
src/
├── config.py                 ~ model name, result limits, minimum closeness
├── fetchers/pypi.py          ~ also reads keywords
├── db/
│   ├── models.py             ~ keywords, embedded_from
│   ├── store.py              ~ saves keywords
│   ├── search_store.py       + reads for preparing and searching
│   └── migrations/versions/0002_search_columns.py   +
├── search/
│   ├── model.py              + loads the model, turns text into numbers
│   ├── text.py               + the text that stands for a package
│   ├── query.py              + finds comparisons and package names in a query
│   └── engine.py             + puts one search together
├── api/app.py                + GET /search and its error answers
├── jobs/
│   ├── prepare_search.py     + prepares new and changed packages
│   └── check_search.py       + runs the test queries and reports the success criteria
└── tests/                    ~ test_*.py for each of the above
```

**Structure Decision**: All new code is under `src/`. `src/spike/` stays untouched and nothing imports it; the
two small ideas reused from it (package text, keyword splitting) are rewritten.

## How the parts fit together

1. `ingest` (run again) stores keywords for every package.
2. `prepare_search` builds each package's text, and embeds it only if it differs from `embedded_from`.
3. `GET /search` calls `search.engine`:
   - `search.query` reads the query and says whether it is a name, a comparison or plain words.
   - `search.engine` picks what to compare against (a stored embedding, or a new one).
   - `db.search_store` returns the closest rows, leaving out the named packages.
   - Rows below the minimum closeness are dropped.
4. `check_search` runs the same engine over `data/test_queries.json`.

## Order of work

1. Write `data/test_queries.json` from the stored names and summaries, before any search is run.
2. Keywords and migration, then reload.
3. Prepare (User Story 1).
4. Search and endpoint (User Story 2), then comparisons (User Story 3).
5. Run `check_search`, set the minimum closeness from its scores (User Story 4), and record the results.

## Decisions to record in the project document

- Section 8: `package` gains `keywords` and `embedded_from`.
- The measured minimum closeness and the test-query results.

## Complexity Tracking

No exceptions.
