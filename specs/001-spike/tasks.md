---
description: "Task list for the feasibility spike"
---

# Tasks: Feasibility Spike

**Input**: [Design documents](./)

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/commands.md, quickstart.md

**Tests**: Included, because FR-021 and the constitution require them. They need no internet or database.

**Organization**: Tasks are grouped by user story, so each story can be built and tested by itself.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can be done at the same time as other [P] tasks in its group (different files)
- **[Story]**: The user story in spec.md that the task belongs to

## Path Conventions

All code is in `src/spike/` and all tests are in `src/spike/tests/`, at the repository root.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Prepare the folder, libraries and settings

- [X] T001 Create `src/spike/__init__.py`, `src/spike/tests/__init__.py`, `src/spike/data/` and `src/spike/tests/samples/`, and ignore `src/spike/data/packages.json` in `.gitignore`
- [X] T002 Write `src/spike/requirements.txt` with exact versions of the libraries in plan.md, each released at least two weeks ago (research.md section 10)
- [X] T003 Install `src/spike/requirements.txt` into `.venv` with `PIP_CACHE_DIR` on D: (quickstart.md step 1), and confirm that every library imports
- [X] T004 [P] Add an optional `HF_HOME` line with a comment to `.env.example`, and add `HF_HOME=D:/pkg-intel/hf-cache` to the private `.env` without showing or changing its other lines

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared parts that every check uses

**⚠️ CRITICAL**: Finish this phase before starting any user story

- [X] T005 [P] Create `src/spike/config.py` with the package list, known vulnerable version, queries, expected answers, pass limits and fallbacks, copied exactly from data-model.md
- [X] T006 [P] Write tests in `src/spike/tests/test_config.py`: 20 unique packages per ecosystem, 5 queries, and every expected answer is in the package list
- [X] T007 [P] Write tests in `src/spike/tests/test_common.py`: result printing ends with one PASS or FAIL line, saved data can be written and read back, missing saved data names the check to run first, and a password never appears in an error message
- [X] T008 Create `src/spike/common.py` with small functions to load `.env`, turn on Windows certificates, hold a check result following data-model.md `Check result.name`, `Check result.passed`, `Check result.measurements`, `Check result.warnings`, `Check result.problem` and `Check result.fallback`, print it as in contracts/commands.md, read and write saved package data, and hide passwords in error text
- [X] T009 [P] Write tests in `src/spike/tests/test_embeddings.py` for building the text of a package from its name, summary and keywords, including empty values, and for ranking by similarity using small made-up vectors
- [X] T010 Create `src/spike/embeddings.py` with functions to build package text, load `all-MiniLM-L6-v2`, embed texts, and rank packages by cosine similarity, with a plain-English error if the model cannot be downloaded

**Checkpoint**: The shared tests pass, and user stories can start

---

## Phase 3: User Story 1 - Confirm the package data exists (Priority: P1) 🎯 MVP

**Goal**: Collect 40 packages, report missing fields, and save the data for the other checks

**Independent Test**: Run `python -m src.spike.check_data`. It reports on all 40 packages, creates `src/spike/data/packages.json`, and ends with PASS or FAIL.

### Tests for User Story 1

> Write these tests first, and check that they fail before writing the code

- [X] T011 [P] [US1] Save small, trimmed sample responses from PyPI, npm and OSV in `src/spike/tests/samples/`, including a deprecated npm package, a Python package with optional and system-specific dependencies, one with `null` dependencies, one owned by an organization with no people, a PyPI project status, and an OSV batch answer with its severity details
- [X] T012 [P] [US1] Write tests in `src/spike/tests/test_fetchers.py` for reading each field, counting dependencies including `null` with and without a wheel (research.md section 3), choosing the Linux wheel before the universal one, adding up unpacked size from the end of a small ZIP made in the test, reading severity and further OSV pages, retrying, recording HTTP 429, and handling a package that does not exist
- [X] T013 [P] [US1] Write tests in `src/spike/tests/test_check_data.py` for the pass rule: all good, an essential field missing, only an optional field missing (warning), one failed package, one rate-limit answer, and no severity for the known vulnerable version. Also test that a failed package keeps its earlier saved copy

### Implementation for User Story 1

- [X] T014 [US1] Create the request helper in `src/spike/fetchers.py` with the pause, timeout, retries, `User-Agent` and rate-limit record from research.md section 4
- [X] T015 [US1] Add PyPI functions to `src/spike/fetchers.py` that return a package following data-model.md `Sample package.ecosystem`, `Sample package.name`, `Sample package.version`, `Sample package.summary`, `Sample package.dependencies`, `Sample package.last_release`, `Sample package.keywords`, `Sample package.unpacked_size_mb`, `Sample package.maintainers`, `Sample package.organization` and `Sample package.deprecated`, reading only the end of each wheel (research.md section 2), and record how many MB were downloaded
- [X] T016 [US1] Add npm functions to `src/spike/fetchers.py` that return a package following data-model.md `Sample package.ecosystem`, `Sample package.name`, `Sample package.version`, `Sample package.summary`, `Sample package.dependencies`, `Sample package.last_release`, `Sample package.keywords`, `Sample package.unpacked_size_mb`, `Sample package.maintainers` and `Sample package.deprecated`
- [X] T017 [US1] Add the OSV batch query and the severity request to `src/spike/fetchers.py` to fill data-model.md `Sample package.vulnerabilities`, and to look up the known vulnerable version
- [X] T018 [US1] Create `src/spike/check_data.py`: collect all packages, continue after a failure, list missing fields by package with a total for each field, save packages and failures while keeping earlier copies of failed packages, look up the known vulnerable version, apply the pass rule, and end with PASS or FAIL
- [X] T019 [US1] Run `python -m src.spike.check_data`, look through `src/spike/data/packages.json` for wrong or surprising values, and fix any reading mistakes

**Checkpoint**: Real data for the 40 packages is saved, or every gap is explained

---

## Phase 4: User Story 2 - Confirm search by meaning works (Priority: P2)

**Goal**: Show whether plain-English searches find sensible packages

**Independent Test**: With saved package data, run `python -m src.spike.check_search`. It shows the top five for each query and ends with PASS or FAIL.

### Tests for User Story 2

- [X] T020 [P] [US2] Write tests in `src/spike/tests/test_check_search.py`: a match in fifth place counts, sixth place does not, 4 of 5 passes, 3 of 5 fails, missed queries are named, and the rank of the first expected package is correct even outside the top five

### Implementation for User Story 2

- [X] T021 [US2] Create `src/spike/check_search.py`: embed the saved packages and queries, print the ranked top five with scores and the rank of the first expected package, warn if fewer than 40 packages were saved, apply the pass rule, and end with PASS or FAIL
- [X] T022 [US2] Run `python -m src.spike.check_search` and record the outcome without changing the expected answers in `src/spike/config.py`
  - Outcome 2026-12-25: PASS, 5 of 5 (first expected ranks 2, 3, 1, 1, 1). Weak spot: for the two "alternative to" and "equivalent of" queries, the package named in the query or an unrelated one ranks first.

**Checkpoint**: The main idea of the product is proven, or its weak queries are known

---

## Phase 5: User Story 3 - Confirm the database can store and search packages (Priority: P3)

**Goal**: Store the saved packages in the `spike` schema and time one similarity search

**Independent Test**: With saved package data and the database running, run `python -m src.spike.check_database` twice. Both runs show the same number of packages stored and end with PASS or FAIL.

### Tests for User Story 3

- [X] T023 [P] [US3] Write tests in `src/spike/tests/test_check_database.py` for the pass rule (row count equal to the saved packages, including fewer than 40, five results, time limit), changing the start of the database address, and a missing address giving clear instructions
- [X] T024 [P] [US3] Write tests in `src/spike/tests/test_cleanup.py`: without `--delete` nothing is deleted, and with it only the `spike` table and schema are named

### Implementation for User Story 3

- [X] T025 [US3] Create `src/spike/check_database.py`: connect, create the `spike` schema and table following data-model.md `Database table.id`, `Database table.ecosystem`, `Database table.name`, `Database table.summary` and `Database table.embedding`, remove rows for packages that are no longer saved, insert or update the packages, time one search, warn if fewer than 40 packages were saved, apply the pass rule, and end with PASS or FAIL
- [X] T026 [US3] Create `src/spike/cleanup.py`: show what would be deleted by default, and with `--delete` drop the known table and then the schema only if it is empty
- [X] T027 [US3] Run `python -m src.spike.check_database` twice and confirm the number of rows stays equal to the number of saved packages and that the list of tables outside the `spike` schema is the same before and after, then run `python -m src.spike.cleanup` without `--delete` and confirm nothing was removed

**Checkpoint**: The database is proven, and the test data can be seen in pgAdmin

---

## Phase 6: User Story 4 - Confirm the search model fits in memory (Priority: P4)

**Goal**: Measure the peak memory of the search model

**Independent Test**: Run `python -m src.spike.check_memory`. It prints the peak memory and limit, and ends with PASS or FAIL.

### Tests for User Story 4

- [X] T028 [P] [US4] Write tests in `src/spike/tests/test_check_memory.py` for the pass rule just under, at and over the limit, for the warning at 900 MB or more, and for a measuring process that fails

### Implementation for User Story 4

- [X] T029 [US4] Create `src/spike/check_memory.py`: start a separate Python process that loads the model, embeds one text and reports its own peak memory, then apply the pass rule, warn at 900 MB or more, and end with PASS or FAIL
- [X] T030 [US4] Run `python -m src.spike.check_memory` three times and confirm that the results are within 10% of each other
  - Outcome 2026-12-25: PASS, 512 to 513 MB peak working set on Windows in three runs. Peak committed memory was 992 MB (one separate measurement). A host with a 512 MB limit would be too small as things stand.

**Checkpoint**: The memory needed for hosting is known

---

## Phase 7: User Story 5 - See one overall answer and keep a record (Priority: P5)

**Goal**: Run everything with one command and save the results

**Independent Test**: Run `python -m src.spike.run_all`. It shows four results and an overall result, and `src/spike/RESULTS.md` says the same.

### Tests for User Story 5

- [X] T031 [P] [US5] Write tests in `src/spike/tests/test_run_all.py` with stand-in checks: all pass, one fails but the rest still run, one crashes but the rest still run, and the results text has the date, measurements and next steps

### Implementation for User Story 5

- [X] T032 [US5] Create `src/spike/run_all.py`: run the four checks in order, continue after a failure or crash, print the summary from contracts/commands.md, and write `src/spike/RESULTS.md`
- [X] T033 [US5] Run `python -m src.spike.run_all`, confirm it takes under 10 minutes, and check that `src/spike/RESULTS.md` matches the terminal

**Checkpoint**: All four risks have a recorded answer

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Final checks and decisions

- [X] T034 Run `python -m pytest src/spike` with every test passing, and confirm that no test uses the internet or database
- [X] T035 Try the failure cases in `specs/001-spike/quickstart.md` step 6, and confirm that messages are clear and never show the password
- [X] T036 [P] Check `src/spike/*.py` against the constitution: functions under about 50 lines, comments on non-obvious parts, and outside calls only in `src/spike/fetchers.py`
- [X] T037 Record the spike results and any changed decision in sections 15 and 16 of `docs/Package-Intelligence-Project.md`, including the download size of PyPI packages and the `polars` size question for feature 2

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup** comes first, then **Foundational**.
- **User stories** come after Foundational.
- **Polish** comes last.

### User Story Dependencies

- **US1**: needs only Foundational.
- **US2 and US3**: can be written after Foundational, but running them needs the data saved by US1.
- **US4**: needs only Foundational.
- **US5**: needs US1 to US4.

```text
Setup -> Foundational -> US1 -> US2 --+
                      |      -> US3 --+--> US5 -> Polish
                      +-----> US4 ----+
```

### Within Each User Story

Write the tests, see them fail, write the code, see them pass, then run the real check.

### Parallel Opportunities

- T005, T006, T007 and T009 use different files.
- In US1, T011, T012 and T013 use different files. T014 to T017 share `src/spike/fetchers.py`, so they go in order.
- After US1, the work for US2, US3 and US4 is independent.

---

## Parallel Example: User Story 1

```text
Together:  T011 samples, T012 test_fetchers.py, T013 test_check_data.py
In order:  T014 -> T015 -> T016 -> T017 -> T018 -> T019
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Finish Setup and Foundational.
2. Finish US1 and look at the real package data.
3. Stop and review. If essential data is missing, decide what to do before continuing.

### Incremental Delivery

1. Add US2, and learn whether search works.
2. Add US3 and US4, and learn whether the database and memory are fine.
3. Add US5 and Polish, then record the decision to continue.

---

## Notes

- Commit after each phase.
- A check that prints FAIL is a valid result. Fix mistakes in the code, but do not change the rules or expected answers to make it pass.
