# Tasks: Vulnerabilities, Dependency Links and Risk Score

**Input**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md),
[data-model.md](./data-model.md), [contracts/commands.md](./contracts/commands.md),
[contracts/search.md](./contracts/search.md), [quickstart.md](./quickstart.md)

**Tests**: Included, because the constitution requires them. Write each story's tests first and see them fail.
No test uses the internet or loads the real model.

## Phase 1: Setup

- [X] T001 Add the OSV and deps.dev fixed addresses to `src/config.py`, with a case in `src/tests/test_config.py`
- [X] T002 [P] Save small samples `osv_batch.json`, `osv_vuln_ghsa.json`, `osv_vuln_pysec.json` (a duplicate of the first) and `depsdev_tree.json` in `src/tests/samples/`, shaped like the live answers

## Phase 2: Foundational (blocks all stories)

- [X] T003 Add tests in `src/tests/test_schema.py` for the new columns, then add them to `src/db/models.py` and in `src/db/migrations/versions/0003_risk_columns.py`: data-model.md `package.vulns_version`, `package.tree_version`, `package.tree_package_count`, `package.tree_depth`, `package.risk_reasons`
- [X] T004 [P] Add tests in `src/tests/test_http.py`, then let `request` in `src/fetchers/http.py` send a `json` body with POST, keeping pauses and retries; add a POST fake to `serve` in `src/tests/fakes.py`
- [X] T005 [P] Add a test in `src/tests/test_store.py`, then make `start_run` take a job name (default `ingest`) and `finish_run` take `new_vulnerabilities` (default 0) in `src/db/store.py`

**Checkpoint**: The tables are ready and `python -m pytest src/tests` passes.

## Phase 3: User Story 1 - Know which packages have open vulnerabilities (P1) MVP

**Goal**: One command stores each package's open vulnerabilities.

**Independent test**: With one vulnerable and one clean package stored, `python -m src.jobs.refresh_risk` stores
rows only for the first, and a second run adds none.

- [X] T006 [P] [US1] Write `src/tests/test_osv.py`: batch paging, one detail request per ID, records merged by ID and alias (keeping `GHSA-`, highest severity, earliest date), withdrawn skipped, severity words and unknown, affected ranges, fixed version above the current one, a failed detail affecting only its packages, a failed batch raising
- [X] T007 [P] [US1] Write `src/tests/test_risk_jobs.py` for vulnerabilities: new ones counted, a repeat adds none, gone ones removed, a failed lookup keeps stored rows and `vulns_version`, stubs not asked, the run recorded with its status, and packages with unpublished dependencies listed (FR-005)
- [X] T008 [US1] Write `src/fetchers/osv.py` as in research.md (data-model.md `vulnerability.severity`, `vulnerability.affected_versions`, `vulnerability.fixed_version`, `vulnerability.published`)
- [X] T009 [US1] Write `src/db/risk_store.py`: list full packages with their versions, replace one package's vulnerabilities and set data-model.md `package.vulns_version`, returning how many are new (`vulnerability.osv_id`), and list packages with unknown dependencies
- [X] T010 [US1] Write `src/jobs/refresh_risk.py` with the vulnerability step, progress lines, summary, run record (data-model.md `ingest_run.job_name`, `ingest_run.packages_updated`, `ingest_run.new_vulnerabilities`, `ingest_run.status`) and `Problem:` messages, as in contracts/commands.md
- [X] T011 [US1] Run `python -m src.jobs.setup_database`, then `python -m src.jobs.refresh_risk` twice on the real data; check the second reports no new vulnerabilities

**Checkpoint**: Vulnerabilities are stored.

## Phase 4: User Story 2 - See a risk score with its reasons (P1)

**Goal**: Every full package has a score from 0 to 100 with five reasons.

**Independent test**: A package with known facts gets the score worked out by hand.

- [X] T012 [P] [US2] Write `src/tests/test_depsdev.py`: package count and levels (shortest paths, with a loop), no dependencies, scoped name encoded, 404 and a non-empty `error` as unknown, other failures raising
- [X] T013 [P] [US2] Write `src/tests/test_risk_parts.py`: every boundary in spec FR-006b and each unknown case
- [X] T014 [P] [US2] Write `src/tests/test_risk_score.py`: weighted sum, rescaling when parts are unknown, the minimums of FR-006a and their wording, label boundaries, changed config used
- [X] T015 [US2] Add to `src/tests/test_risk_jobs.py`: a tree asked only when the version changed, depth unknown when the package's dependency list is unknown even if deps.dev answers, a failed tree request keeping what is stored, stubs unscored, an old `vulns_version` counted as not checked, and `score_risk` making no requests
- [X] T016 [P] [US2] Write `src/fetchers/depsdev.py` as in research.md "Dependency trees"
- [X] T017 [P] [US2] Write `src/risk/__init__.py`, `src/risk/config.py` (weights, points per severity, minimums, age, maintainer and tree limits, label boundaries) and `src/risk/parts.py`: one function per part returning a value from 0 to 1, or unknown, and a reason
- [X] T018 [US2] Write `src/risk/score.py`: combine the parts, rescale, round to a whole number, apply minimums, give reasons with points and the label, as in contracts/commands.md "Reasons" (data-model.md `package.risk_score`, `package.risk_reasons`)
- [X] T019 [US2] Add to `src/db/risk_store.py`: save a tree (data-model.md `package.tree_version`, `package.tree_package_count`, `package.tree_depth`), read the facts for scoring (data-model.md "Facts given to the scorer"; depth unknown if `package.direct_dependency_count` is empty), and save scores (`package.risk_score`, `package.risk_reasons`)
- [X] T020 [US2] Write `src/jobs/score_risk.py`, and add the tree and scoring steps to `src/jobs/refresh_risk.py`
- [X] T021 [US2] Run `python -m src.jobs.refresh_risk` and `python -m src.jobs.score_risk` on the real data; time both (SC-003, SC-005)

**Checkpoint**: All full packages are scored.

## Phase 5: User Story 3 - See risk in search results (P2)

**Goal**: Search results show score, label and reasons.

**Independent test**: Search for a scored package and see all three.

- [X] T022 [US3] Add tests in `src/tests/test_search_engine.py` and `src/tests/test_api.py`: the three fields of contracts/search.md, "not scored" for an unscored package, and order unchanged by risk
- [X] T023 [US3] Read data-model.md `package.risk_score` and `package.risk_reasons` in `src/db/search_store.py`, and add the fields to results in `src/search/engine.py`
- [X] T024 [US3] Start the app and show one search with its risk fields

**Checkpoint**: All three stories work.

## Phase 6: Polish

- [X] T025 [P] Add the two commands to `README.md`
- [X] T026 Follow `quickstart.md`, including 10 packages checked against osv.dev (SC-002)
- [ ] T027 Give the developer 20 scores with reasons to review (SC-006), and note weights to tune
- [X] T028 Record the decisions listed in plan.md and the results in `docs/Package-Intelligence-Project.md`

## Phase 7: Earlier-version fallback (added after the first real run)

- [X] T029 [US2] Add tests for the fallback in `src/tests/test_depsdev.py`, `test_risk_parts.py` and `test_risk_jobs.py`, then implement it in `src/fetchers/depsdev.py`, `src/risk/`, `src/db/risk_store.py` and `src/jobs/refresh_risk.py` (data-model.md `package.tree_version`)
- [X] T030 [US2] Run it on the real data, time a first run (SC-003) and update the documents

## Dependencies and order

- Setup, then Foundational, then the stories.
- US1 comes first. US2 needs its vulnerability rows and job. US3 needs US2's scores.
- Within a story: tests, then code, then the real run.

## Parallel work

- US1: T006 and T007.
- US2: T012, T013 and T014; then T016 and T017.
- Tasks that touch the same file (`risk_store.py`, `refresh_risk.py`, `test_risk_jobs.py`) stay in order.

## Implementation strategy

**MVP**: Phases 1 to 3, which already answer "does this package have known vulnerabilities?". Then add scores,
then show them in search. Stop at each checkpoint to run the tests and show the result.
