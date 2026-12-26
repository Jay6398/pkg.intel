# Tasks: npm Packages

**Input**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md),
[data-model.md](./data-model.md), [contracts/commands.md](./contracts/commands.md),
[contracts/search.md](./contracts/search.md), [quickstart.md](./quickstart.md)

**Tests**: Included, because FR-016 and the constitution require them. Write each story's tests first and see
them fail. No test loads the real model or uses the internet.

## Phase 1: Setup

- [X] T001 Add the npm addresses (registry, downloads, ranking file) and `ECOSYSTEMS = ("pypi", "npm")` to `src/config.py`, with a case in `src/tests/test_config.py`
- [X] T002 [P] Save small samples `npm_package.json`, `npm_scoped.json`, `npm_downloads.json` and `npm_top.js` in `src/tests/samples/`, shaped like the live answers, with made-up maintainer names

## Phase 2: Foundational (blocks all stories)

- [X] T003 Move `PackageData` to `src/fetchers/package.py`, adding `ecosystem` and `weekly_downloads` (data-model.md `package.ecosystem`, `package.weekly_downloads`, "PackageData"); update `src/fetchers/pypi.py`, `src/tests/fakes.py` and `src/tests/test_pypi.py`
- [X] T004 Add tests in `src/tests/test_store.py`: the same name in both ecosystems gives two packages; stubs and maintainers (data-model.md `maintainer.source`) stay in their ecosystem; an empty `weekly_downloads` keeps the stored value
- [X] T005 In `src/db/store.py`, take the ecosystem from `PackageData` instead of the constant, pass it to `stored_release`, and save `weekly_downloads` when present (FR-009, data-model.md `maintainer.source`); update the `stored_release` call in `src/jobs/ingest.py` and its test in `src/tests/test_store.py` to match
- [X] T006 Keep search and preparation working after T005: move the `ECOSYSTEM` filter used by `src/db/search_store.py` into that file, then run `python -m pytest src`

**Checkpoint**: Both ecosystems can be saved. All existing tests pass.

## Phase 3: User Story 1 - Load popular npm packages (P1) MVP

**Goal**: The loader stores npm packages with their details, dependencies and maintainers.

**Independent test**: `python -m src.jobs.ingest --ecosystem npm --limit 10` stores 10 packages.

- [X] T007 [P] [US1] Write `src/tests/test_npm.py`: every stored field (data-model.md `package.latest_version`, `package.summary`, `package.keywords`, `package.size_mb`, `package.last_release`, `package.is_deprecated`); the dependency rules of research.md section 4 including alias, git and file entries; keywords as text or list; missing summary, size and maintainers; a failed download count; a scoped name; a document with no latest version
- [X] T008 [P] [US1] Add tests in `src/tests/test_top_packages.py` and `src/tests/test_build_package_list.py`: the npm ranking is read in order, a name with characters npm forbids is refused, and a failed or short list for either ecosystem leaves the file unchanged, and `--ecosystem npm` keeps the PyPI rows
- [X] T009 [US1] Add tests in `src/tests/test_ingest.py`: `--ecosystem`, both by default with the limit per ecosystem, the right fetcher per row, one failure not stopping the rest, and PyPI data unchanged by an npm load
- [X] T010 [US1] Write `src/fetchers/npm.py`: `fetch_package(name, stats, known=None)` as in research.md sections 2 to 5 (data-model.md `package.name`, `package.latest_version`, `package.summary`, `package.keywords`, `package.size_mb`, `package.last_release`, `package.is_deprecated`, `package_dependency.version_range`)
- [X] T011 [US1] Add the npm ranking to `src/fetchers/top_packages.py`, and write both ecosystems in `src/jobs/build_package_list.py`, with an `--ecosystem` option and npm downloads left empty (FR-001, FR-002, contracts/commands.md)
- [X] T012 [US1] Update `src/jobs/ingest.py`: read `(ecosystem, name)` rows, add `--ecosystem`, pick the fetcher and show the ecosystem on each line, as in contracts/commands.md (FR-003, FR-004)
- [X] T013 [US1] Run `python -m src.jobs.build_package_list --ecosystem npm`, check that the PyPI rows of `data/packages.csv` are unchanged and npm rows are added, then load 10 npm packages

**Checkpoint**: Ten npm packages are stored.

## Phase 4: User Story 2 - Run it again safely (P2)

**Goal**: Repeat loads update without duplicates.

**Independent test**: Load the same packages twice and compare the counts.

- [ ] T014 [US2] Add npm cases to `src/tests/test_ingest.py`: a second load creates no duplicates, changed dependencies and maintainers replace the old links, and a failed reload keeps earlier data
- [ ] T015 [US2] Run `python -m src.jobs.ingest` twice; record times, counts and failures (SC-001 to SC-003), and compare 5 npm packages with their public pages (SC-004)

**Checkpoint**: About 100 npm and 100 PyPI packages are stored and stay stable.

## Phase 5: User Story 3 - Search both ecosystems together (P3)

**Goal**: One search covers both, with an optional limit to one.

**Independent test**: The three requests in quickstart.md.

- [ ] T016 [US3] Add npm and cross-ecosystem queries to `data/test_queries.json` from stored names and summaries, **before any two-ecosystem search is run** (FR-017): a new group `npm` of at least 10 queries, with `"ecosystem:name"` expected answers, and `"ecosystem": "pypi"` on every existing query
- [ ] T017 [P] [US3] Write `src/tests/test_names.py` and `src/tests/test_language.py`: PyPI and npm matching, `lodash.debounce` against `lodash-debounce`, a name in both; each wording of research.md section 6, "JavaScript parser", "parser for JavaScript", "for Python files", two languages
- [ ] T018 [P] [US3] Add to `src/tests/test_search_query.py`: scoped names, a comparison with a name stored in both, and the existing cases with the new catalogue
- [ ] T019 [US3] Add to `src/tests/test_search_engine.py` and `src/tests/test_api.py`: results carry `ecosystem`; the setting and the language limit results; the setting wins with a note; both same-named packages come first and the rest are ranked against both descriptions; "express in Python" returns only PyPI packages; a comparison leaves the name out of both; another `ecosystem` value gives 422 with its own sentence
- [ ] T020 [P] [US3] Write `src/search/names.py`: build an index of stored `(ecosystem, name)` pairs and look a word up by each ecosystem's rule (FR-012, data-model.md "Search")
- [ ] T021 [P] [US3] Write `src/search/language.py`: return the asked ecosystem, or none, and the query without the language wording (FR-014)
- [ ] T022 [US3] Update `src/search/query.py` to allow scoped names and use `names.py` (FR-013)
- [ ] T023 [US3] Update `src/db/search_store.py`: cover both ecosystems, take an optional ecosystem, and identify packages by ecosystem and name
- [ ] T024 [US3] Update `src/search/engine.py`: the ecosystem setting, then language, then both; notes and `ecosystem` on each result, as in contracts/search.md (FR-011, FR-014, FR-015)
- [ ] T025 [US3] Add the `ecosystem` parameter to `GET /search` in `src/api/app.py`
- [ ] T026 [US3] Show the ecosystem in `src/jobs/prepare_search.py`, with an npm case in `src/tests/test_prepare_search.py` (FR-010)
- [ ] T027 [US3] Update `src/jobs/check_search.py` and `src/tests/test_check_search.py`: per-query `ecosystem`, expected answers written as `ecosystem:name` (bare names still match), and a criterion labelled `npm` for the `npm` group (SC-005 of this spec; the existing SC-005 label stays the speed check)
- [ ] T028 [US3] Run `python -m src.jobs.prepare_search` and `python -m src.jobs.check_search`, and the quickstart.md requests; record SC-005 and SC-006 and how the PyPI queries compare with before

**Checkpoint**: Search covers both ecosystems.

## Phase 6: Polish

- [ ] T029 [P] Record in `docs/Package-Intelligence-Project.md` the npm ranking, the ecosystem filter and language rules, and the measured results (plan.md "Decisions to record")
- [ ] T030 Run `python -m pytest src` and every step of `specs/004-npm-ingestion/quickstart.md`

## Dependencies

- Phase 1, then Phase 2, then User Story 1.
- User Story 2 needs User Story 1.
- User Story 3's code and tests need only Phase 2; its live run (T028) needs User Story 2's data.
- T022 follows T020; T024 follows T021 to T023; T025 follows T024; T026 follows T023.

## Parallel examples

- **US1**: T007 and T008 (different test files).
- **US3**: T017 and T018; then T020 and T021.

## Implementation strategy

The MVP is Phases 1 to 3: npm packages stored. Then repeat loads, then search. Show the output at each
checkpoint and commit after each phase.
