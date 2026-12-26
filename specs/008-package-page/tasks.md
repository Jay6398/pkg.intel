---
description: "Tasks for the package page"
---

# Tasks: Package Page

**Input**: Design documents in `specs/008-package-page/`: plan.md, spec.md, research.md, data-model.md,
contracts/, quickstart.md

**Tests**: Required (spec FR-017, constitution III). Write each story's tests first and see them fail.

**Rules for every task**: functions fit on one screen; `src/ui/` reads only through the API; colours only as CSS
variables; every value from the API or the address is escaped before it goes into HTML; no SVG (research.md,
decision 2).

## Format: `[ID] [P?] [Story] Description`

**[P]** means the task can be done at the same time as its neighbours.

## Phase 1: Setup

- [ ] T001 [P] Add `GRAPH_DRAW_LIMIT = 40` and `SIMILAR_COUNT = 3` to `src/config.py`
- [ ] T002 [P] Create the empty package `src/details/__init__.py`

## Phase 2: Foundational (blocks all stories)

- [ ] T003 Write `src/tests/test_ui_links.py`: building a package address keeps `q` and `ecosystem`; scoped names
      round-trip; `parse_package` rejects a missing ecosystem, an unknown one, `..`, `?`, `#`, spaces and names over
      214 characters
- [ ] T004 Create `src/ui/links.py`: `package_link(ecosystem, name, q, chip)`, `back_link(q, chip)` and
      `parse_package(value)`, which returns (ecosystem, name) or None. Only a valid name may reach an API address
- [ ] T005 Move the search view from `src/ui/app.py` to `src/ui/search_view.py` without changing behaviour; `app.py`
      keeps page setup, theme and the top bar, and picks the view from `package` in the address. Existing tests in
      `src/tests/test_ui_page.py` must pass unchanged

**Checkpoint**: the search page works as before.

## Phase 3: User Story 1 - Open a package and judge it (P1) MVP

**Goal**: from a result to the package's facts and score, and back.

**Independent Test**: search, open a result, read the page, go back.

### Tests

- [ ] T006 [P] [US1] Create `src/tests/test_package_api.py` for `GET /packages/...` (contracts/api.md): facts,
      naming rules, scoped names, stub, not tracked, unknown values, unknown score parts, database errors
- [ ] T007 [P] [US1] Create `src/tests/test_ui_package.py`: tiles with unknown values, the sentence (research.md,
      decision 7), five score bars, both install commands, escaped markup; with `AppTest` and a pretend client:
      facts shown, not tracked, stub, loading failure, the back link
- [ ] T008 [P] [US1] In `src/tests/test_ui_client.py` test `package()`: ok, 404, unavailable, and the name encoded
      in the path; in `src/tests/test_ui_components.py` expect a card's name to link to its page

### Implementation

- [ ] T009 [US1] Create `src/db/package_store.py`: `get_package(engine, ecosystem, name)` and
      `names(engine, ecosystem)`
- [ ] T010 [US1] Create `src/details/service.py`: find by exact name, then by `search.names.lookup_key`; raise the
      graph module's `NotTracked`; return the facts with data-model.md `Details.loaded`, and reasons with
      `Reason.points` and `Reason.max` (research.md, decision 6)
- [ ] T011 [US1] Add `GET /packages/{ecosystem}/{name:path}` to `src/api/app.py`
- [ ] T012 [US1] Add `package(ecosystem, name)` to `src/ui/api_client.py`; a 404 is its own reply state,
      `missing`; the unavailable sentence is the one in contracts/page.md
- [ ] T013 [US1] Make a card's name a link in `src/ui/components.py`, passing `q` and the chip from
      `src/ui/search_view.py`. Every later package link (graph, list, similar) passes the same two on (FR-003)
- [ ] T014 [US1] Create `src/ui/package_parts.py`: heading, install command with its Copy button (research.md,
      decision 4), four tiles, score bars (green, the
      maintainers bar amber to orange, as in `docs/design.md` section 4), messages from contracts/page.md. A
      name-only package shows only the heading, its message and "Depended on by"
- [ ] T015 [US1] Create `src/ui/package_view.py` and `src/ui/package.css`; load both style files in
      `src/ui/theme.py`; add "Back to results" to the top bar in `src/ui/app.py`; extend the no-hex and variable
      tests in `src/tests/test_ui_theme.py` to `package.css`

**Checkpoint**: run it and show a package page. This is the MVP.

## Phase 4: User Story 2 - Vulnerabilities and maintainers (P2)

**Independent Test**: open npm `request`, then a package with none.

- [ ] T016 [US2] Add to `src/tests/test_package_api.py` and `src/tests/test_ui_package.py`: none known, not checked,
      a new version after the check, no fixed version, worst first, organisation marked, no maintainers
- [ ] T017 [US2] Add `maintainers()` and `vulnerabilities()` to `src/db/package_store.py`, and both to
      `src/details/service.py`, following data-model.md `Details.vulnerabilities_checked`, `Details.vulnerabilities`,
      `Vulnerability.severity` and `Vulnerability.fixed_version`
- [ ] T018 [US2] Add their two cards to `src/ui/package_parts.py`, `src/ui/package_view.py` and `src/ui/package.css`

**Checkpoint**: "none known" and "not checked" are never confused.

## Phase 5: User Story 3 - The graph and blast radius (P3)

**Independent Test**: compare `requests` and `idna` with the stored links.

### Tests

- [ ] T019 [P] [US3] In `src/tests/test_graph_service.py` and `src/tests/test_graph_api.py`, expect `links` in the
      blast radius
- [ ] T020 [P] [US3] Create `src/tests/test_ui_graph.py`: the 40 limit keeps the nearest; positions do not overlap;
      loops and repeats appear once; levels 1 to 3; lines only between neighbouring columns; node links keep `q` and the chip, and escaping
- [ ] T021 [P] [US3] Add page tests to `src/tests/test_ui_package.py`: tabs, levels, counts, list holds every
      package, unknown dependencies, deeper levels note, one failing section leaves the others

### Implementation

- [ ] T022 [US3] Return `links` from `blast_radius` in `src/graph/service.py`
- [ ] T023 [US3] Add `graph()` and `blast_radius()` to `src/ui/api_client.py`
- [ ] T024 [US3] Create `src/ui/graph_layout.py`: pure functions choosing and placing nodes and lines
      (research.md, decision 3)
- [ ] T025 [US3] Create `src/ui/graph_html.py`: nodes as links built with `links.package_link`, keeping `q` and the
      chip, lines as turned boxes, full name as a tooltip, and the "All packages" list. Colours as in `docs/design.md` section 4: the main package a glowing primary circle,
      dependencies outlined in the accent colour, dependents in the low-risk green, lines to match
- [ ] T026 [US3] Add the graph card to `src/ui/package_view.py` and `src/ui/package.css`: the two tabs and the level
      control (both `required=True`), notes from contracts/page.md ("more levels below" when a fetched
      package is deeper than the chosen level, or the API says `truncated`), drawing scrolls inside the card

**Checkpoint**: both directions match the database.

## Phase 6: User Story 4 - Similar packages (P4)

**Independent Test**: open `httpx`.

- [ ] T027 [US4] Test in `src/tests/test_search_engine.py` and `src/tests/test_ui_package.py`: similar links keep `q` and the chip; itself left out, other
      ecosystem left out, cut-off applied, at most 3, order by closeness, not prepared gives none
- [ ] T028 [US4] Add `similar()` to `src/search/engine.py` and use it in `src/details/service.py` (data-model.md
      `Similar`)
- [ ] T029 [US4] Add the "Similar, but different" row, each risk as number, LOW/MED/HIGH label and colour (the
      mockup's bare number breaks constitution VI), to `src/ui/package_parts.py`, `src/ui/package_view.py` and
      `src/ui/package.css`

**Checkpoint**: all four stories work.

## Phase 7: Polish

- [ ] T030 Work through `specs/008-package-page/quickstart.md` in a browser, both themes and 360px, compare with
      `docs/design/dark-package.png` and `light-package.png`
- [ ] T031 Measure text contrast, including over the blobs, and check keyboard focus on every control in
      `src/ui/package.css`
- [ ] T032 Open every stored package through `GET /packages` and the two graph addresses without an error, time
      them, and compare 5 per ecosystem with `specs/008-package-page/data-model.md` tables in the database
- [ ] T033 [P] Update `README.md`, `docs/design.md` and `docs/Package-Intelligence-Project.md` (endpoint, page,
      results)
- [ ] T034 Run `python -m pytest` over `src/` and record the result in `docs/Package-Intelligence-Project.md`

## Dependencies & Execution Order

- Phases 1 and 2, then User Story 1. The others build on its page.
- US2, US3 and US4 are independent but share `package_view.py` and `package.css`, so do them in order.
- Phase 7 comes last.

## Parallel Examples

- Setup: T001, T002
- US1 tests: T006, T007, T008
- US3 tests: T019, T020, T021

## Implementation Strategy

1. **MVP**: Phases 1 to 3, shown running.
2. Then vulnerabilities and maintainers, the graph, and similar packages, running the app after each.
3. Finish with the checks and documents. Commit after each phase.
