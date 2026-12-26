# Implementation Plan: Vulnerabilities, Dependency Links and Risk Score

**Branch**: `006-risk-score` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

## Summary

Two new fetchers read vulnerabilities (OSV.dev) and dependency tree sizes (deps.dev). A new `risk` module turns
stored facts into a score with reasons, using one config file. One command refreshes the data and scores, a
second rescores without the internet, and search results show the score. Reasons for the choices are in
[research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 in `.venv`

**Primary Dependencies**: No new libraries. `packaging` (already installed) compares version numbers.

**Storage**: The existing local PostgreSQL. One migration adds five columns to `package`
([data-model.md](./data-model.md)).

**Testing**: pytest with the test database and saved sample answers from OSV and deps.dev.

**Target Platform**: Windows 11, PowerShell

**Project Type**: Web API and command-line jobs

**Performance Goals**: 200 packages checked in under 5 minutes; rescoring under 30 seconds

**Constraints**: Free sources only. Searching reads only the database.

**Scale/Scope**: About 200 full packages now, 3,000 at M7

## Constitution Check

*Checked before research and again after design. Result: pass.*

| Principle | Result | How the plan meets it |
|---|---|---|
| I. Simple Python | Pass | No new libraries; scoring is one small function per part |
| II. Modular | Pass | Outside calls only in `fetchers`; scoring in `risk`, with its own config file |
| III. Tested | Pass | Saved samples for both fetchers; a test per scoring rule and per command |
| IV. Database first | Pass | Search reads stored scores only; a migration adds the columns; reasons stored with each score |
| V. Secrets and deletion | Pass | Fixed hosts, no keys. Only vulnerability rows that the source no longer reports are removed, never packages |
| VI. Design system | Not applicable | No screens |
| VII. One feature at a time | Pass | npm is merged; this is the only open feature |
| Free tools only | Pass | Both sources are free and need no key |

On principle V: removing outdated vulnerability rows is a refresh of copied data that can be fetched again, so it
needs no dry-run mode. A failed lookup removes nothing.

## Project Structure

### Documentation (this feature)

```text
specs/005-risk-score/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/commands.md, contracts/search.md
├── checklists/requirements.md
└── tasks.md                  # created later by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`, changed files `~`.

```text
src/
├── config.py                        ~ OSV and deps.dev addresses
├── fetchers/
│   ├── http.py                      ~ can also POST
│   ├── osv.py                       + vulnerability IDs and details, duplicates merged
│   └── depsdev.py                   + size and levels of a dependency tree
├── db/
│   ├── models.py                    ~ new columns
│   ├── migrations/versions/0003_*   + adds them
│   ├── risk_store.py                + reads facts, saves vulnerabilities, trees and scores
│   ├── store.py                     ~ run records take a job name
│   └── search_store.py              ~ also reads score and reasons
├── risk/
│   ├── config.py                    + weights, thresholds, label boundaries
│   ├── parts.py                     + one function per part: value 0 to 1 and a reason
│   └── score.py                     + combines the parts, applies the minimums, gives the label
├── search/engine.py                 ~ results carry score, label and reasons
├── jobs/
│   ├── refresh_risk.py              + vulnerabilities, trees, then scores
│   └── score_risk.py                + scores only, no internet
└── tests/                           ~ test_osv.py, test_depsdev.py, test_risk_parts.py, test_risk_score.py,
                                       test_risk_jobs.py and updates; samples/osv_*.json, depsdev_*.json
```

**Structure Decision**: Extend the existing modules and add `risk`, which the constitution already names.

## How the parts fit together

1. `refresh_risk`:
   - asks OSV for the IDs affecting each full package's current version, then the details of each ID once;
   - merges duplicates and replaces that package's stored vulnerabilities;
   - asks deps.dev for the tree of each package whose version changed since it was last asked;
   - scores every full package and records the run in `ingest_run`.
2. `score_risk` runs only the last step, after a config change.
3. `risk.score` gets plain values (no database objects), so it is easy to test.
4. `GET /search` reads the stored score and reasons; the label comes from the config boundaries.

## Order of work

1. Migration and columns.
2. OSV fetcher, saving, and the command (User Story 1).
3. deps.dev fetcher, `risk` module, `score_risk` (User Story 2).
4. Search results (User Story 3).
5. Run on the real data, check 10 packages by hand, review 20 scores, record the results.

## Risks

- deps.dev may not know a release published very recently. Depth is then unknown and asked again next run.
- deps.dev counts platform-specific optional packages, so some npm trees look bigger than one install.
- A malware advisory without a severity counts as medium, as the spec says. Revisit before on-demand adds (M8).
- Most popular packages have no open vulnerability on their latest version, so many scores will be low.

## Decisions to record in the project document

- Section 6: what OSV and deps.dev are used for.
- Section 8: the new `package` columns.
- Section 11: how each part is measured, the severity minimums and the rule for unknown parts.
- Section 15: the results of the first run.

## Complexity Tracking

No exceptions.
