# Tasks: Dependency Graph and Blast Radius

**Input**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md),
[data-model.md](./data-model.md), [contracts/graph.md](./contracts/graph.md), [quickstart.md](./quickstart.md)

**Tests**: Included, because the constitution requires them. Write each story's tests first and see them fail.
No test uses the internet or loads the real model. Tests pass a `FakeModel` to `create_app`, as
`src/tests/test_api.py` does.

## Phase 1: Setup

- [X] T001 Add `networkx==3.6.1` with a one-line comment to `requirements.txt` and run `pip install -r requirements.txt`
- [X] T002 [P] Add `GRAPH_MAX_LEVELS = 3` to `src/config.py`, with a case in `src/tests/test_config.py`

## Phase 2: Foundational (blocks both stories)

- [X] T003 Write `src/tests/test_graph_service.py` cases for the reads and the lookup: one ecosystem only, development-only links skipped, an exact name, `Typing_Extensions` finding `typing-extensions`, a capitalised npm name, a scoped npm name, and an unstored name giving nothing. Add a helper to `src/tests/fakes.py` that stores a small made-up set of packages and links with `store.py`
- [X] T004 Write `src/db/graph_store.py`: one function returning an ecosystem's packages and links in one session, with the columns in data-model.md "Read"
- [X] T005 Write `src/graph/__init__.py` and `src/graph/service.py` with: building a networkx `DiGraph`, finding a package (exact name, then `names.lookup_key` from `src/search/names.py`), and turning a stored row into a node (data-model.md `Graph node.name`, `Graph node.version`, `Graph node.dependencies`, `Graph node.risk_score`, `Graph node.risk_label`, `Graph node.risk_reasons`)

**Checkpoint**: A stored package can be found in its graph.

## Phase 3: User Story 1 - See what a package pulls in (P1) MVP

**Goal**: `GET /graph/{ecosystem}/{name}` returns the graph to 3 levels.

**Independent test**: Store a made-up chain deeper than 3, ask for the top package, and compare packages, levels
and links.

- [X] T006 [P] [US1] Write `src/tests/test_graph_walk.py` for the graph: shortest levels, nothing past the limit, `truncated` true only when a listed package needs an unlisted one, a loop ending, all links between listed packages, and a package alone
- [X] T007 [P] [US1] Write `src/tests/test_graph_api.py` for the endpoint: the shape in contracts/graph.md, a scoped npm name in the path, the 404 and 422 sentences, `not loaded` and `not published` nodes, and unchanged row counts after a request
- [X] T008 [US1] Write `src/graph/walk.py`: functions taking a `DiGraph` of ids that return levels within a limit, whether more exists, and the links between listed ids
- [X] T009 [US1] Add the graph answer to `src/graph/service.py`, taking the level limit from `GRAPH_MAX_LEVELS` in `src/config.py` (data-model.md `Dependency graph.max_levels`, `Dependency graph.truncated`, `Dependency graph.nodes`, `Dependency graph.links`, `Graph node.level`), ordered as data-model.md "Rules"
- [X] T010 [US1] Add `GET /graph/{ecosystem}/{name:path}` to `src/api/app.py` with the errors in contracts/graph.md; change the 500 sentence to "Something went wrong." and update `src/tests/test_api.py`

**Checkpoint**: Graphs work; `python -m pytest src` passes.

## Phase 4: User Story 2 - See who is affected by a package (P1)

**Goal**: `GET /blast-radius/{ecosystem}/{name}` lists every stored dependent.

**Independent test**: In the same made-up set, ask for the bottom package and check every package above it is
listed once with its distance.

- [X] T011 [US2] Add to `src/tests/test_graph_walk.py`: dependents at shortest distance with no limit, none, a loop not listing the root; and to `src/tests/test_graph_api.py`: totals, a stub asked directly, the note, a scoped npm name in the path, the 404 and 422 sentences, an unchanged `risk_score` and unchanged row counts after a request
- [X] T012 [US2] Add the dependents function to `src/graph/walk.py`
- [X] T013 [US2] Add the blast radius answer to `src/graph/service.py` (data-model.md `Blast radius.total`, `Blast radius.direct`, `Blast radius.packages`, `Blast radius.note`), ordered by distance then name
- [X] T014 [US2] Add `GET /blast-radius/{ecosystem}/{name:path}` to `src/api/app.py`

**Checkpoint**: Both stories work; `python -m pytest src` passes.

## Phase 5: Polish

- [X] T015 Start the app and follow `specs/006-graph-service/quickstart.md`, showing the answers
- [X] T016 Check 5 packages per ecosystem against the stored links (SC-001); ask both endpoints for every stored package, record errors and the 95th-percentile time (SC-002, SC-003) and row counts before and after (SC-004). Use a throwaway script outside the repository
- [X] T017 [P] Describe the two endpoints in `README.md` and update its status line
- [X] T018 Record in `docs/Package-Intelligence-Project.md` the decisions listed in plan.md and the results

## Dependencies and order

- Setup, then Foundational, then the stories, then Polish.
- US2 reuses the lookup and node code from Phase 2 and adds to the same files as US1, so do US1 first.
- Within a story: tests, then code.

## Parallel work

- T002 can run beside T001.
- US1: T006 and T007 (different files).
- US2 tasks share files with each other and with US1, so they stay in order.

## Implementation strategy

**MVP**: Phases 1 to 3, the dependency graph. Then add the blast radius. Stop at each checkpoint to run the tests
and show the result.
