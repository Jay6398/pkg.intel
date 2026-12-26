---
description: "Task list for the data foundation"
---

# Tasks: Data Foundation

**Input**: [Design documents](./)

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/commands.md, quickstart.md

**Tests**: Included, because FR-020 and the constitution require them. No test contacts the internet. Tests of
stored data use the test database.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can be done at the same time as other [P] tasks in its group (different files)
- **[Story]**: The user story in spec.md that the task belongs to

## Phase 1: Setup

- [X] T001 Create `src/db/`, `src/fetchers/`, `src/jobs/`, `src/tests/` and `src/tests/samples/` with `__init__.py` files, and `data/`
- [X] T002 Write `requirements.txt` with the exact versions in research.md and `src/spike/requirements.txt` for the libraries in plan.md (not the model libraries), plus `numpy`, which `pgvector` needs, then install it into `.venv` with `PIP_CACHE_DIR` on D:
- [X] T003 [P] Add `TEST_DATABASE_URL` with a placeholder and a comment to `.env.example`
- [X] T004 Create the `package_intel_test` database on the local server, and add its `TEST_DATABASE_URL` to `.env` without showing or changing the other lines (quickstart.md step 2)

## Phase 2: Foundational

**⚠️ Finish before any user story.**

- [X] T005 [P] Write tests in `src/tests/test_config.py` (default limit 100, list size 1,500) and `src/tests/test_common.py` (passwords and database addresses are hidden)
- [X] T006 [P] Create `src/config.py` with the source addresses, request settings, reference system, default limit and list size
- [X] T007 Create `src/common.py` to load `.env`, use Windows certificates and describe errors without the password
- [X] T008 Write tests in `src/tests/test_session.py`, then create `src/db/session.py`: build an engine from `DATABASE_URL`, with plain messages when it is missing or unreadable

## Phase 3: User Story 1 - Create the database structure (Priority: P1) 🎯 MVP

**Goal**: One command creates every table.

**Independent Test**: Run `python -m src.jobs.setup_database` on an empty database, then again.

- [X] T009 [US1] Create `src/tests/conftest.py`: read `TEST_DATABASE_URL`, refuse any database name not ending in `_test`, fail with instructions if it is missing or stopped, run the migrations once on that address, and empty the tables before each test that uses the database fixture. Tests that do not ask for it need no database (FR-021)
- [X] T010 [P] [US1] Write tests in `src/tests/test_database_guard.py` for the refusal, the messages, and that migrations go to the address passed in, not to `DATABASE_URL`
- [X] T011 [P] [US1] Write tests in `src/tests/test_schema.py`: all 9 tables exist, the unique rules hold, deleting a package removes its own records, and running the migration again changes nothing
- [X] T012 [US1] Create `src/db/models.py` for `package` following data-model.md `package.ecosystem`, `package.name`, `package.size_mb`, `package.direct_dependency_count`, `package.dependents_count`, `package.is_deprecated`, `package.is_active`, `package.is_pinned`, `package.is_stub`, `package.source`, `package.embedding`, `package.latest_version`, `package.summary`, `package.last_release`, `package.added_at`, `package.updated_at`, `package.weekly_downloads` and `package.risk_score`
- [X] T013 [US1] Add to `src/db/models.py` the other tables, following data-model.md `package_dependency.version_range`, `package_dependency.is_dev_only`, `maintainer.is_organisation`, `package_maintainer.package_id`, `package_usage.view_count`, `ingest_run.status`, `vulnerability.osv_id`, `fetch_job.package_id`, `cleanup_run.dry_run`, `package_dependency.package_id`, `package_dependency.depends_on_id`, `maintainer.username`, `maintainer.source`, `package_maintainer.package_id`, `package_maintainer.maintainer_id`, `package_usage.package_id`, `package_usage.search_hit_count`, `package_usage.last_accessed_at`, `package_usage.first_added_at`, `ingest_run.job_name`, `ingest_run.started_at`, `ingest_run.finished_at`, `ingest_run.new_vulnerabilities`, `ingest_run.packages_updated`, `vulnerability.package_id`, `vulnerability.severity`, `vulnerability.affected_versions`, `vulnerability.fixed_version`, `vulnerability.published`, `fetch_job.ecosystem`, `fetch_job.name`, `fetch_job.status`, `fetch_job.error_message`, `fetch_job.requested_by`, `fetch_job.requested_at`, `fetch_job.finished_at`, `cleanup_run.started_at`, `cleanup_run.finished_at`, `cleanup_run.packages_deleted`, `cleanup_run.db_size_before_mb`, `cleanup_run.db_size_after_mb` and `cleanup_run.status`
- [X] T014 [US1] Create `alembic.ini`, `src/db/migrations/env.py` and the first migration in `src/db/migrations/versions/`, which enables `vector` and creates the tables without touching anything else. `env.py` must use the database address passed in by the caller, and read `DATABASE_URL` only when none is passed
- [X] T015 [US1] Write tests in `src/tests/test_setup_database.py`, then create `src/jobs/setup_database.py` (contracts/commands.md)
- [X] T016 [US1] Run the setup command twice and confirm the tables, and that the `spike` schema and its rows are unchanged

## Phase 4: User Story 2 - Load popular packages (Priority: P2)

**Goal**: The package list and the loader.

**Independent Test**: `python -m src.jobs.ingest --limit 10` stores 10 full packages with links and stubs.

### Tests

- [X] T017 [P] [US2] Save trimmed sample responses in `src/tests/samples/` (ranked list, PyPI package, organisation-owned package, project status)
- [X] T018 [P] [US2] Write tests in `src/tests/test_http.py`: retries, `Retry-After`, not found, identification
- [X] T019 [P] [US2] Write tests in `src/tests/test_pypi.py`: fields, dependencies with version ranges and normalised names, wheel choice, size from the file end, organisation with and without people, deprecation
- [X] T020 [P] [US2] Write tests in `src/tests/test_top_packages.py` and `src/tests/test_build_package_list.py`: 1,500 rows written, and a failed or short download leaves the file unchanged
- [X] T021 [P] [US2] Write tests in `src/tests/test_store.py`: a package is saved with links, stubs and usage record; a stub is completed and keeps its links; self and circular dependencies; a failure saves nothing
- [X] T022 [P] [US2] Write tests in `src/tests/test_ingest.py`: default and given limit, limit below 1 rejected, one failure does not stop the run, progress lines, summary, run record, dependents count, and plain messages for a stopped database, missing tables or a missing list file (FR-019)

### Implementation

- [X] T023 [US2] Create `src/fetchers/http.py` with the pause, timeout, retries, `Retry-After` and identification
- [X] T024 [P] [US2] Create `src/fetchers/top_packages.py` and `src/jobs/build_package_list.py`, writing the file described in data-model.md "The package list file", with the exit codes in contracts/commands.md
- [X] T025 [US2] Create `src/fetchers/pypi.py` (research.md sections 4 and 5). A size that cannot be downloaded is left empty with a warning
- [X] T026 [US2] Create `src/db/store.py`: save one package in one transaction (research.md section 7), following data-model.md `package.name`, `package.source`, `package_dependency.depends_on_id`, `maintainer.username` and `package_usage.first_added_at`
- [X] T027 [US2] Create `src/jobs/ingest.py`: read the list, apply the limit, load each package, show progress, recount dependents, write the run record following data-model.md `ingest_run.status` and `ingest_run.packages_updated`. Give plain messages for a stopped database, missing tables or a missing list file (FR-019), with the output and exit codes in contracts/commands.md
- [X] T028 [US2] Run `python -m src.jobs.build_package_list`, then `python -m src.jobs.ingest --limit 10`, and look through the stored rows for wrong values

## Phase 5: User Story 3 - Run it again safely (Priority: P3)

**Goal**: Repeat runs update, never duplicate or erase.

**Independent Test**: Load twice with the same limit and compare the counts.

- [ ] T029 [P] [US3] Add tests to `src/tests/test_store.py` and `src/tests/test_ingest.py`: no duplicates, changed links are replaced, a failed package keeps its data, an unchanged version is not measured again, a missing size is measured, packages beyond the limit stay curated, and a stopped run is recorded as `failed` and can be rerun
- [ ] T030 [US3] Add the stored version and size lookup to `src/db/store.py` and skip measuring in `src/fetchers/pypi.py` when unchanged (FR-023)
- [ ] T031 [US3] Make `src/jobs/ingest.py` close the run record and recount dependents when a run is stopped or nothing loads (FR-011)
- [ ] T032 [US3] Run `python -m src.jobs.ingest` twice, time the first, and confirm unchanged counts, at least 95 of 100 full packages, and under 10 minutes

## Phase 6: Polish

- [ ] T033 Run `python -m pytest src` with every test passing, and confirm none uses the internet or the development database
- [ ] T034 Try quickstart.md step 4, including a stopped database, and compare 5 packages with pypi.org
- [ ] T035 [P] Check `src/` against the constitution: short functions, comments, outside calls only in `src/fetchers/`, no import from `src/spike/`
- [ ] T036 [P] Update sections 8 and 15 of `docs/Package-Intelligence-Project.md` with the three changes in plan.md and the results
- [ ] T037 [P] Update `README.md` setup and load commands to match what was built

## Dependencies & Execution Order

```text
Setup -> Foundational -> US1 -> US2 -> US3 -> Polish
```

Each story needs the one before it: loading needs tables, and rerunning needs a loader. Within a story, write
the tests, see them fail, write the code, see them pass, then run the real command.

## Parallel Opportunities

- US1: T010 and T011.
- US2: T017 to T022 are separate test files. T024 is independent of T025 and T026.
- Polish: T035 to T037.

```text
Together: T018 test_http.py, T019 test_pypi.py, T021 test_store.py
In order: T023 -> T025 -> T026 -> T027
```

## Implementation Strategy

1. **MVP**: Setup, Foundational and US1. Look at the empty tables in pgAdmin.
2. Add US2 and check the first 10 packages before loading more.
3. Add US3, load 100, then Polish.

Commit after each phase, when asked.
