# Tasks: Plain-English Search

**Input**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md),
[data-model.md](./data-model.md), [contracts/search.md](./contracts/search.md), [quickstart.md](./quickstart.md)

**Tests**: Included, because FR-015 and the constitution require them. Write each story's tests first and see
them fail. No test loads the real model or uses the internet.

## Phase 1: Setup

- [X] T001 Add `sentence-transformers==6.3.0`, `torch==2.15.0`, `transformers==5.26.0`, `fastapi==0.168.0`, `uvicorn==0.56.0` and `httpx2==2.18.1` to `requirements.txt`, and install them in `.venv`
- [X] T002 Add `MODEL_NAME`, `DEFAULT_RESULTS` (10), `MAX_RESULTS` (50), `MAX_QUERY_LENGTH` (200), `MIN_CLOSENESS` (0.30, research.md section 7) and `TEST_QUERIES_PATH` to `src/config.py`, with a case in `src/tests/test_config.py`
- [X] T003 [P] Write `data/test_queries.json` (data-model.md `TestQuery.query`, `TestQuery.group`, `TestQuery.expected`, `TestQuery.left_out`) from the stored names and summaries only, noting how many different packages the comparisons name, **before any search is run** (FR-014)

## Phase 2: Foundational (blocks all stories)

- [X] T004 Add tests: keywords split by commas or spaces, and empty, in `src/tests/test_pypi.py`; keywords saved and replaced on reload in `src/tests/test_store.py`
- [X] T005 Read `info.keywords` into `PackageData.keywords` (default empty) in `src/fetchers/pypi.py`, following research.md section 1
- [X] T006 Add `Package.keywords` and `Package.embedded_from` (data-model.md `package.keywords`, `package.embedded_from`) to `src/db/models.py`, with migration `src/db/migrations/versions/0002_search_columns.py`; check `src/tests/test_schema.py` passes
- [X] T007 Save keywords in `upsert_package` in `src/db/store.py`
- [X] T008 Run `python -m src.jobs.setup_database` then `python -m src.jobs.ingest`, and confirm stored packages now have keywords
- [X] T009 [P] Add tests for `build_text` and `embedded_from` in `src/tests/test_search_text.py`, and for local-first loading and `ModelError` in `src/tests/test_search_model.py`
- [X] T010 Write `src/search/__init__.py` and `src/search/text.py`: `build_text(name, summary, keywords)` and `embedded_from(model_name, text)` (data-model.md `package.embedded_from`)
- [X] T011 Write `src/search/model.py`: `ModelError`, `load_model()` (local copy first, then download) and `embed(model, texts)` returning lists (research.md section 3)
- [X] T012 Add a `FakeModel` with chosen vectors padded to 384, and a helper that stores a package for search tests, to `src/tests/fakes.py`

**Checkpoint**: Keywords are stored and text can be turned into numbers.

## Phase 3: User Story 1 - Prepare stored packages (P1) MVP

**Goal**: One command makes every full package searchable.

**Independent test**: Run it twice. The first run prepares 100, the second prepares none.

- [X] T013 [US1] Add tests in `src/tests/test_prepare_search.py` for the four acceptance scenarios, a name-only package, a changed model name, and one failure not stopping the rest
- [X] T014 [US1] Write `src/db/search_store.py`: read full packages (id, name, summary, keywords, `embedded_from`), count stubs, and save one embedding with its `embedded_from` (data-model.md `package.embedding`)
- [X] T015 [US1] Write `src/jobs/prepare_search.py` with progress lines, totals, exit codes and plain errors, as in contracts/search.md "Commands" (FR-002 to FR-004)
- [X] T016 [US1] Run `python -m src.jobs.prepare_search` twice and check the counts and the time (SC-006)

**Checkpoint**: All full packages are prepared.

## Phase 4: User Story 2 - Search in plain English (P2)

**Goal**: `GET /search` returns the closest packages.

**Independent test**: Send "HTTP client library" and read the results.

- [X] T017 [US2] Add tests in `src/tests/test_search_engine.py`: best-first order, limit, unknown values stay `None`, a name-only query lists that package first, "lightweight" causes no sorting by size, and several notes are joined into one message; and add tests for the `name` and `words` kinds in `src/tests/test_search_query.py`
- [X] T018 [US2] Add tests in `src/tests/test_api.py` for the answer shape, every 422 case, and 503 for database down, missing tables, nothing prepared and model not loaded, and 500 for an unexpected error, with no password or address in any answer
- [X] T019 [US2] Add to `src/db/search_store.py`: stored full names, one package's stored embedding, the prepared count, and nearest packages by cosine distance with names to leave out (research.md section 4)
- [X] T020 [US2] Write `src/search/query.py`: `parse(query, stored_names)` returning a `ParsedQuery` (data-model.md `ParsedQuery.kind`, `ParsedQuery.named`, `ParsedQuery.unknown`, `ParsedQuery.other_words`), for the kinds `name` and `words`, comparing names with `canonicalize_name`
- [X] T021 [US2] Write `src/search/engine.py`: `search(engine, model, query, limit)` returning results (data-model.md `SearchResult.name`, `SearchResult.summary`, `SearchResult.size_mb`, `SearchResult.direct_dependency_count`, `SearchResult.closeness`), `left_out`, `unknown` and `message`, following research.md section 6 and contracts/search.md "Answer" (FR-007, FR-007a, FR-008)
- [X] T022 [US2] Write `src/api/__init__.py` and `src/api/app.py`: `create_app()` that takes the engine and model for tests and loads them once at start-up, `GET /search`, and the error answers of contracts/search.md (FR-005, FR-006, FR-013)
- [X] T023 [US2] Start the API and try quickstart.md step 3 for the plain, name-only and empty queries

**Checkpoint**: Plain searches work end to end.

## Phase 5: User Story 3 - Ask for an alternative (P3)

**Goal**: The named package is never an answer to a comparison.

**Independent test**: "alternative to requests" returns no `requests`.

- [X] T024 [US3] Extend the tests in `src/tests/test_search_query.py` for every phrase in research.md section 5: capitals and `-_.` spellings, two or more names, stubs and unknown names (reported or not, as in FR-011), "would like", "instead of writing SQL", and "`<name>` alternative"
- [X] T025 [US3] Add tests in `src/tests/test_search_engine.py` for the four acceptance scenarios, two named packages, a named package with no summary or keywords, and the extra words changing what is compared (FR-010)
- [X] T026 [US3] Add the `comparison` kind to `src/search/query.py` (FR-009, research.md section 5)
- [X] T027 [US3] In `src/search/engine.py`, build the comparison text (the name if a package has no summary or keywords, research.md section 6), leave the named packages out, and fill `left_out`, `unknown` and `message` (FR-010, FR-011)

**Checkpoint**: Comparisons work.

## Phase 6: User Story 4 - Know when nothing matches (P4)

**Goal**: Unrelated packages are not shown as answers.

**Independent test**: "video game engine" returns the no-match message.

- [X] T028 [US4] Add tests in `src/tests/test_search_engine.py`: none close enough, only some close enough, and a named package kept although the others are dropped
- [X] T029 [US4] Drop results below `MIN_CLOSENESS` and set the no-match message in `src/search/engine.py` (FR-012)
- [X] T030 [US4] Add tests in `src/tests/test_check_search.py` for the pass rules of SC-001 to SC-005
- [X] T031 [US4] Write `src/jobs/check_search.py`: run `data/test_queries.json`, print top results with closeness, print the score ranges of typed queries and of package-to-package matches apart, and judge SC-001 to SC-005 (contracts/search.md "Commands")
- [X] T032 [US4] Run `python -m src.jobs.check_search`, set `MIN_CLOSENESS` in `src/config.py` from the scores, and run it again. Do not edit expected answers to make a query pass; report any criterion that still fails

**Checkpoint**: The success criteria are measured.

## Phase 7: Polish

- [X] T033 [P] Update `README.md` with the prepare, API and check commands for PowerShell
- [X] T034 [P] Record in `docs/Package-Intelligence-Project.md` the two new columns (section 8), the minimum closeness and the test-query results
- [X] T035 Run all of `specs/003-search/quickstart.md` and `python -m pytest src`

## Dependencies

- Setup, then Foundational, then US1, US2, US3, US4, then Polish.
- The stories run in order: US2 needs prepared packages (tests store their own, so only the live check needs
  US1), and US3 and US4 extend the engine written in US2.
- T003 must be finished before T016, the first use of the real model.

## Parallel opportunities

- T003 alongside T001 and T002.
- T009, then T010 and T011, which touch different files.
- In US2, the tests T017 and T018. In US3, T024 and T025.
- T033 and T034.

## Implementation strategy

The smallest useful step is US1, but the first thing worth showing is US1 and US2 together (T001 to T023): a
working search. Then add comparisons (US3) and the no-match rule (US4), showing the app after each.
