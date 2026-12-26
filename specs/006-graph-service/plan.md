# Implementation Plan: Dependency Graph and Blast Radius

**Branch**: `007-graph-service` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

## Summary

A new `graph` module builds a networkx graph from the stored dependency links and answers two questions: what a
package pulls in (to 3 levels) and which stored packages depend on it. Two new endpoints return the answers.
Nothing is fetched and nothing is written. Reasons for the choices are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 in `.venv`; the code must still run on 3.11

**Primary Dependencies**: networkx 3.6.1, pinned in `requirements.txt`. It is a library for graphs: you add
points and links, then ask it for shortest distances. Version 3.7 is installed now (torch brought it in) but needs
Python 3.12.

**Storage**: The existing local PostgreSQL. No migration.

**Testing**: pytest with the test database and small made-up dependency sets

**Target Platform**: Windows 11, PowerShell

**Project Type**: Web API

**Performance Goals**: 95% of requests under 1 second

**Constraints**: Reads only the database

**Scale/Scope**: About 200 full packages, 535 stubs and 940 links now; about 3,000 full packages at M7

## Constitution Check

*Checked before research and again after design. Result: pass.*

| Principle | Result | How the plan meets it |
|---|---|---|
| I. Simple Python | Pass | Small functions; networkx does the walking; no cache |
| II. Modular | Pass | Reads in `db`, graph logic in `graph` with no database code, the API only connects them |
| III. Tested | Pass | Tests for the graph functions, the reads and both endpoints |
| IV. Database first | Pass | No outside calls, no writes, no table changes. Risk score shown with its reasons |
| V. Secrets and deletion | Pass | Nothing is deleted; error answers are fixed sentences |
| VI. Design system | Not applicable | No screens |
| VII. One feature at a time | Pass | Risk score is merged; this is the only open feature |
| Free tools only | Pass | networkx is free and runs locally |

The new dependency is the one the constitution names for graphs.

## Project Structure

### Documentation (this feature)

```text
specs/006-graph-service/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/graph.md
├── checklists/requirements.md
└── tasks.md                  # created later by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`, changed files `~`.

```text
requirements.txt                 ~ networkx==3.6.1
src/
├── config.py                    ~ GRAPH_MAX_LEVELS = 3
├── db/graph_store.py            + reads one ecosystem's packages and links
├── graph/
│   ├── __init__.py              +
│   ├── walk.py                  + plain graph questions: levels, more below, dependents
│   └── service.py               + finds the package and puts an answer together
├── api/app.py                   ~ two endpoints
└── tests/                       + test_graph_walk.py, test_graph_service.py, test_graph_api.py
```

**Structure Decision**: Extend the existing layout and add `graph`, which the constitution already names.

## How the parts fit together

1. The endpoint checks the ecosystem and calls `graph.service`.
2. `service` asks `db.graph_store` for that ecosystem's packages and links, then finds the named package using
   the naming rules in `search/names.py`.
3. `walk` gets only ids and links, so it can be tested without a database.
4. `service` adds name, version, risk and status to each id and returns a dataclass.

## Order of work

1. Pin networkx; add the level limit.
2. Database reads and the graph endpoint (User Story 1).
3. Blast radius (User Story 2).
4. Run on the real data, check 5 packages per ecosystem by hand, time every package, update the documents.

## Risks

- Each request reads one ecosystem's whole graph. That is small now; time it again at M7 and only then consider a
  cache or a database query that walks the links.
- npm graphs look shallow while most links end at stubs. The answer marks them.
- Links hold one version of each package, so the graph can differ from the deps.dev tree behind the risk score.

## Decisions to record in the project document

- Section 8 needs no change.
- A new note on the graph: 3 levels, stubs as end points, blast radius without a level limit.
- Section 15: the results of the first run.

## Complexity Tracking

No exceptions.
