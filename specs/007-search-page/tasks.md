---
description: "Tasks for the search page"
---

# Tasks: Search Page

**Input**: Design documents in `specs/007-search-page/`: plan.md, spec.md, research.md, data-model.md,
contracts/, quickstart.md

**Tests**: Required (spec FR-017, constitution III). Write each story's tests first and see them fail.

**Rules for every task**: functions fit on one screen; `src/ui/` reads only through the API; colours only as CSS
variables; every value from the API is passed through `html.escape` (research.md, decision 3).

## Format: `[ID] [P?] [Story] Description`

**[P]** means the task touches different files from its neighbours and can be done at the same time.

## Phase 1: Setup

- [X] T001 Add `streamlit==1.68.0` to `requirements.txt` with a one-line comment, install with
      `python -m pip install -r requirements.txt`, and check the existing tests still pass
- [X] T002 [P] Add `API_URL = "http://127.0.0.1:8000"` (the default only),
      `SEARCH_TIMEOUT_SECONDS = 30` and `STATUS_TIMEOUT_SECONDS = 5` to `src/config.py`; add a commented
      `API_URL` line to `.env.example`
- [X] T003 [P] Create `.streamlit/config.toml` with the dark theme from `docs/design.md` section 7, `headless`
      left unset, `client.toolbarMode = "minimal"`,
      `client.showErrorDetails = "none"` (crash details must not reach the browser, FR-011) and
      `browser.gatherUsageStats = false`
- [X] T004 [P] Create the empty package `src/ui/__init__.py`

## Phase 2: Foundational (blocks all stories)

- [X] T005 Test every branch of `src/ui/api_client.py` in `src/tests/test_ui_client.py` with a pretend
      `requests.get`: a `.env` value for `API_URL` is used, and no message contains an address
- [X] T006 Create `src/ui/api_client.py` with a `Reply(state, data, message)` dataclass (data-model.md,
      `Reply.state`) and `search(query, ecosystem)`: 200 is `ok`; 422 is `refused` with the API's `error`;
      another error status with an `error` sentence is `unavailable` with that sentence; no connection, timeout or
      unreadable answer is `unavailable` with the fixed sentence in `contracts/page.md`. It never raises and
      never includes an address. Read the `API_URL` environment variable when a request is made, not at import, after
      `common.load_settings()`, so a value in `.env` counts; otherwise use `config.API_URL`

**Checkpoint**: the page has a safe way to ask for results.

## Phase 3: User Story 1 - Search and compare packages (P1) MVP

**Goal**: type a query and compare the matches as cards, in dark.

**Independent Test**: with prepared packages, search "HTTP client library", open "Why this score".

### Tests

- [X] T007 [P] [US1] In `src/tests/test_api.py`, `src/tests/test_search_engine.py` and `src/tests/fakes.py`,
      expect `last_release` in each result (`contracts/api.md`), both when stored and when `null`, including a
      query that is only a package name
- [X] T008 [P] [US1] Create `src/tests/test_ui_components.py`: size, dependency and age texts including every
      unknown value; risk ring for low, medium, high and not scored; every reason listed with its points or `?`;
      markup in a name, summary, reason or message comes out escaped
- [X] T009 [P] [US1] Create `src/tests/test_ui_page.py` with `AppTest` and a pretend `api_client`: no search
      before a query; submitting shows cards and fills `q`; choosing npm searches npm at once with the
      last submitted query; opening with `q` and
      `ecosystem` searches at once; an unknown `ecosystem` means All; a left-out message is shown

### Implementation

- [X] T010 [US1] Read `Package.last_release` in `details()` and `nearest()` in `src/db/search_store.py`, and add
      `SearchResult.last_release` to `to_result()` in `src/search/engine.py` (data-model.md,
      `SearchResult.last_release`)
- [X] T011 [P] [US1] Create `src/ui/styles.css`: dark variables from `docs/design.md` 10.3, fonts, header, hero,
      search box, chips, buttons, card grid (two columns, one under 700px), risk ring, tags, `<details>`, lime
      focus outlines, no hover lift when reduced motion is set; the two blurred blobs;
      page width at most 1120px with 40px sides (16px on phones); under 700px a 40px headline and chips that
      scroll sideways; style Streamlit's own widgets with the variables
- [X] T012 [P] [US1] Create `src/ui/components.py`: pure functions returning HTML for the hero (wording in
      research.md, decision 8), match count line, message, risk ring, card and card grid
      (`contracts/page.md`, "A card"); the age text is short, such as `2w ago`, and takes `today` as a parameter
- [X] T013 [US1] Create `src/ui/theme.py` with `apply_theme()` that loads `styles.css` with `st.html` (dark only
      for now)
- [X] T014 [US1] Create `src/ui/app.py`: wide page; theme; hero; an `st.form` with the query box and Search
      button; an `st.segmented_control` outside the form for All, PyPI, npm
      (`required=True`, All by default) that searches at once with the last submitted query; read and write `q` and
      `ecosystem` with `st.query_params` (FR-002a); keep the last `ok` answer in `st.session_state` keyed by query
      and ecosystem; Search always asks again; draw the cards with `st.html`

**Checkpoint**: run both programs (quickstart.md) and show a search. This is the MVP.

## Phase 4: User Story 2 - Understand why there are no results (P2)

**Goal**: the page always says whether it is searching, found nothing or cannot search.

**Independent Test**: search for something no package does, then stop the API and search again.

- [X] T015 [US2] Add to `src/tests/test_ui_page.py`: no good match shows the API's sentence and no cards;
      `refused` shows the rule; pressing Search with an empty box shows the
      rule, while opening without `q` shows nothing; `unavailable` shows its sentence and keeps the query; a failed answer is not kept,
      so trying again asks again; a second search replaces the first one's cards and message
- [X] T016 [US2] In `src/ui/app.py` and `src/ui/components.py`, show "Searching..." with `st.spinner` while
      waiting, and draw the `no good match`, `refused` and `unavailable` states from data-model.md
      "Which state the page shows"

**Checkpoint**: every state in FR-009 can be produced.

## Phase 5: User Story 3 - See how fresh the data is (P3)

**Goal**: the header shows the logo and the date the data was last updated.

**Independent Test**: compare the header date with the latest runs in `ingest_run`.

### Tests

- [X] T017 [P] [US3] Create `src/tests/test_status.py`: the older of the two jobs' latest dates; `partial`
      counts; `failed` and `running` do not; one job never run gives `null`; database errors give the sentences
      in `contracts/api.md`
- [X] T018 [P] [US3] Add header tests to `src/tests/test_ui_components.py` ("synced 26 Dec 2026" and "last update
      unknown") and `src/tests/test_ui_client.py` (status failure gives unknown)

### Implementation

- [X] T019 [US3] Create `src/db/status_store.py` with `last_finished(engine, job_name)`: the latest
      `IngestRun.finished_at` whose `status` is `success` or `partial`
- [X] T020 [US3] Add `GET /status` to `src/api/app.py` for the jobs `ingest` and `refresh_risk`, returning the
      older UTC date or `null` (research.md, decision 9)
- [X] T021 [US3] Add `status()` to `src/ui/api_client.py`, and a header with the dark logo from
      `assets/brand/svg/` (as a data URI) and the date to `src/ui/components.py`, `src/ui/app.py` and
      `src/ui/styles.css`

**Checkpoint**: the header date matches the database.

## Phase 6: User Story 4 - Choose dark or light (P4)

**Goal**: a moon and sun toggle that is remembered.

**Independent Test**: switch to light, refresh, open the plain address in a new tab.

### Tests

- [X] T022 [P] [US4] Create `src/tests/test_ui_theme.py`: only `light` gives light, anything else dark; the
      cookie script can only contain `dark` or `light`; both variable sets in `styles.css` define the same names;
      every text and background pair, including tags, buttons and the headline ends, is at least 4.5:1
      (research.md, decision 7); no hex colour appears outside the two variable blocks in `src/ui/`
- [X] T023 [US4] Add to `src/tests/test_ui_page.py`: switching theme keeps the query and results without asking
      the API again

### Implementation

- [X] T024 [US4] In `src/ui/styles.css`, add the light variables under `:root:has([data-theme="light"])`, the
      text shade variables from research.md decision 7 in both themes, and use them for risk labels, tags and the
      headline
- [X] T025 [US4] In `src/ui/theme.py`, read the `theme` cookie with `st.context.cookies`, keep the choice in `st.session_state` (take the toggle's new value
      before writing any styles, so it applies on the same click), write the cookie with `st.html(..., unsafe_allow_javascript=True)`, add the hidden
      `data-theme` element, and return the matching logo file (research.md, decisions 4 and 5)
- [X] T026 [US4] In `src/ui/app.py`, add the toggle at the top right of the header: a two-part `st.segmented_control` (`required=True`) with moon and
      sun icons, pass the logo file from `apply_theme` to the header, help "Switch theme", and words that screen readers hear but
      are visually hidden

**Checkpoint**: all four stories work.

## Phase 7: Polish

- [ ] T027 Work through every row of `specs/007-search-page/quickstart.md` in a real browser, in both themes and
      at 360px, compare with `docs/design/dark-search.png` and `light-search.png`, check names a screen reader would hear
      for the toggle and buttons, check the headline and text lying over the blurred blobs still reach 4.5:1 in
      both themes, and fix what differs
- [ ] T028 With the API running, time `api_client.search` for each query in `data/test_queries.json` (95%
      under 2 seconds), then confirm by eye in the browser that cards for three of them appear within 2 seconds
- [ ] T029 [P] Update `README.md`: replace "Screens (not built yet)" with how to start the page
- [ ] T030 [P] Update `docs/design.md`: `src/ui/` instead of `app/`, the text shades, the theme cookie
- [ ] T031 [P] Update `docs/Package-Intelligence-Project.md`: the page, `/status`, and section 15 results
- [ ] T032 Run `python -m pytest` over `src/tests/` and record the result in `docs/Package-Intelligence-Project.md`

## Dependencies & Execution Order

- Phase 1, then Phase 2, then User Story 1. The other stories build on the page it creates.
- US2, US3 and US4 do not depend on each other, but they share `app.py`, `components.py` and `styles.css`, so do
  them one after another in priority order.
- Phase 7 comes last.

## Parallel Examples

- Setup: T002, T003, T004
- US1: the tests T007, T008, T009; then T011 and T012
- US3: T017, T018
- Polish: T029, T030, T031

## Implementation Strategy

1. **MVP**: Phases 1 to 3. Run it and show it before going on.
2. Add the states, then the header date, then the themes, running the app after each.
3. Finish with the checks against the mockups and the documents.

Commit after each phase.
