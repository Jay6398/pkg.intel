# Implementation Plan: npm Packages

**Branch**: `005-npm-ingestion` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

## Summary

Add an npm fetcher that returns the same `PackageData` as the PyPI one, so one loader and one set of save
functions serve both ecosystems. Then make search cover both: each result says its ecosystem, names are
matched by each ecosystem's rules, clear language wording or an `ecosystem` setting limits the results. No
table changes. Reasons for the choices are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 in `.venv`

**Primary Dependencies**: No new libraries. Uses what `requirements.txt` already has.

**Storage**: The existing local PostgreSQL with pgvector. No migration: every column exists.

**Testing**: pytest with the test database, saved sample responses and the fake model.

**Target Platform**: Windows 11, PowerShell

**Project Type**: Web API and command-line jobs

**Performance Goals**: 100 npm packages loaded in under 10 minutes; 95% of queries under 1 second

**Constraints**: Free sources only. Searching reads only the database.

**Scale/Scope**: About 200 full packages plus stubs after this feature

## Constitution Check

*Checked before research and again after design. Result: pass.*

| Principle | Result | How the plan meets it |
|---|---|---|
| I. Simple Python | Pass | No new libraries; small functions; language wording is a few fixed patterns |
| II. Modular | Pass | npm calls only in `fetchers`; the shared `PackageData` moves to its own module |
| III. Tested | Pass | Saved npm samples; tests for each new module and each changed rule |
| IV. Database first | Pass | Search reads only the database; loading uses upserts |
| V. Secrets and deletion | Pass | Fixed hosts, names checked before use in an address; nothing is deleted |
| VI. Design system | Not applicable | No screens |
| VII. One feature at a time | Pass | Search is merged; this is the only open feature |
| Free tools only | Pass | All sources are free and need no key |

## Project Structure

### Documentation (this feature)

```text
specs/004-npm-ingestion/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/commands.md, contracts/search.md
├── checklists/requirements.md
└── tasks.md                  # created later by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`, changed files `~`.

```text
data/packages.csv             ~ npm rows added
data/test_queries.json        ~ npm and cross-ecosystem queries
src/
├── config.py                 ~ npm addresses, ecosystems
├── fetchers/
│   ├── package.py            + PackageData, shared by both fetchers
│   ├── pypi.py               ~ fills in the ecosystem
│   ├── npm.py                + reads one package from npm
│   └── top_packages.py       ~ also reads the npm ranking
├── db/
│   ├── store.py              ~ ecosystem comes from the data; saves weekly downloads
│   └── search_store.py       ~ both ecosystems, optional limit to one
├── search/
│   ├── names.py              + matches a word to stored packages by each ecosystem's rules
│   ├── language.py           + finds clear wording such as "in Python"
│   ├── query.py              ~ scoped names, uses names.py
│   └── engine.py             ~ ecosystem setting, language, notes
├── api/app.py                ~ optional `ecosystem` parameter
├── jobs/
│   ├── build_package_list.py ~ both lists
│   ├── ingest.py             ~ --ecosystem, both fetchers
│   ├── prepare_search.py     ~ shows the ecosystem
│   └── check_search.py       ~ per-query ecosystem, npm criterion
└── tests/                    ~ test_npm.py, test_names.py, test_language.py and updates; samples/npm_*.json
```

**Structure Decision**: Extend the existing modules. `src/spike/` stays untouched and unimported.

## How the parts fit together

1. `build_package_list` downloads the chosen rankings (both by default) and writes the file only if all
   succeed. For this feature it is run with `--ecosystem npm`, so the PyPI names stay as they are.
2. `ingest` reads `(ecosystem, name)` rows and picks the fetcher for each. Saving is the same for both.
3. `prepare_search` embeds every full package. PyPI packages are unchanged, so they are not redone.
4. `GET /search`:
   - `search.language` reads any clear language wording and takes it out of the query.
   - `search.engine` chooses the ecosystem: the setting first, else the language, else both.
   - `search.query` reads what is left; `search.names` finds named packages.
   - `db.search_store` returns the closest rows within that ecosystem.

## Order of work

1. npm ranking and the new list file.
2. Shared `PackageData`, npm fetcher, saving and loader (User Stories 1 and 2).
3. Write the new test queries from the stored names and summaries, before any two-ecosystem search.
4. Search across both, names, filter and language (User Story 3).
5. Prepare, run `check_search`, record the results.

## Risks

- The dependents ranking is heavy in build and test tools (`eslint`, `babel-*`), and includes old packages
  such as `request`. That is real usage, and useful for risk scores later.
- Search quality may shift now that two ecosystems compete for the top results. The existing PyPI queries are
  rerun limited to PyPI, over the same PyPI names, so the comparison is like for like.

## Decisions to record in the project document

- Section 6: npm packages are ranked by number of dependents, from `npm-high-impact`.
- Sections 6 and 9: the `ecosystem` filter and the language wording rules.
- Section 15: the load and search results.

## Complexity Tracking

No exceptions.
