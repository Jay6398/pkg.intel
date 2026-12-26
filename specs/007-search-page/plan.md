# Implementation Plan: Search Page

**Branch**: `007-search-page` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

## Summary

A Streamlit page in a new `ui` module asks the existing API for matches and draws them as cards, in dark or
light. The API gains two small things: the last release date in each search result, and a `/status` answer with
the date the data was last updated. Reasons for the choices are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 in `.venv`; the code must still run on 3.11

**Primary Dependencies**: streamlit 1.68.0, new, pinned in `requirements.txt`. It turns a Python script into a
web page and runs the script again after every click. `requests` (already pinned) calls the API.

**Storage**: The existing local PostgreSQL. No migration.

**Testing**: pytest. Streamlit's `AppTest` runs the page without a browser, with a pretend API.

**Target Platform**: Windows 11, PowerShell, a current browser

**Project Type**: Web app (the page) in front of a web API

**Performance Goals**: 95% of searches show cards within 2 seconds

**Constraints**: The page reads only through the API. Colours come only from CSS variables.

**Scale/Scope**: One screen, up to 10 cards

## Constitution Check

*Checked before research and again after design. Result: pass.*

| Principle | Result | How the plan meets it |
|---|---|---|
| I. Simple Python | Pass | Small functions; HTML is built from plain strings; one new dependency, named in the constitution |
| II. Modular | Pass | `ui` only calls the API. The new database reads are in `db` |
| III. Tested | Pass | Tests for the API changes, the client, the cards, the theme, the states and the contrast |
| IV. Database first | Pass | No outside calls, no writes, no table changes. Risk always has its reasons |
| V. Secrets and deletion | Pass | Nothing is deleted; error messages are fixed sentences. `.env.example` gains `API_URL` |
| VI. Design system | Pass | Design colours kept for shapes. Added text shades where they miss 4.5:1 (research, decision 7) |
| VII. One feature at a time | Pass | Graph service is merged; this is the only open feature |
| Free tools only | Pass | Streamlit is free and runs locally. Google Fonts is free |

## Project Structure

### Documentation (this feature)

```text
specs/007-search-page/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/api.md, contracts/page.md
├── checklists/requirements.md
└── tasks.md                  # created later by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`, changed files `~`.

```text
requirements.txt                 ~ streamlit==1.68.0
.env.example                     ~ API_URL
.streamlit/config.toml           + dark theme for Streamlit's own widgets; menu hidden
src/
├── config.py                    ~ API_URL, how long to wait
├── db/search_store.py           ~ also reads last_release
├── db/status_store.py           + when each job last finished
├── search/engine.py             ~ SearchResult.last_release
├── api/app.py                   ~ GET /status
├── ui/
│   ├── __init__.py              +
│   ├── app.py                   + the page: header, search form, states
│   ├── api_client.py            + calls the API and sorts out what went wrong
│   ├── components.py            + HTML for the header, hero, cards and messages
│   ├── theme.py                 + reads and saves the choice, loads the styles
│   └── styles.css               + colour variables for both themes, layout
└── tests/                       + test_status.py, test_ui_client.py, test_ui_components.py,
                                   test_ui_theme.py, test_ui_page.py
```

**Structure Decision**: `docs/design.md` names an `app/` folder. New modules go under `src/`, so the page is
`src/ui/`, matching the `ui` module the constitution names.

## How the parts fit together

1. `ui/app.py` applies the theme, then asks `api_client` for `/status` to draw the header.
2. The query and ecosystem come from the form, or from the page address on a fresh visit.
3. `api_client.search` returns a reply that is `ok`, `refused` or `unavailable`. It never raises.
4. `components` turns the reply into HTML, escaping every value. These are plain functions, so they are tested
   without Streamlit.
5. A good answer is kept for the session, so switching theme does not search again. Failures are not kept.

## Order of work

1. Pin Streamlit. Add `last_release` and `/status` to the API.
2. The client, the cards and the search page in dark (User Story 1).
3. The states (User Story 2), then the header date (User Story 3).
4. The theme toggle and the light colours (User Story 4).
5. Run it, check both themes and a narrow screen against the mockups, time the searches, update the documents.

## Risks

- Streamlit's own widgets are styled through its internal HTML, which can change between versions. The version is
  pinned; check the look after any upgrade.
- The theme cookie needs a small script (`unsafe_allow_javascript`). It is fixed text with one of two words; nothing
  typed or fetched goes into it.
- Fonts come from Google Fonts. Without a connection the system font is used.
- `python -m streamlit run` must be started from the project root, where `.streamlit/config.toml` is.

## Decisions to record

- `docs/design.md`: the added text shades, `src/ui/` instead of `app/`, and the theme saved in a cookie.
- `docs/Package-Intelligence-Project.md`: the page and `/status`, and the first run's results.
- `README.md`: how to start the page.

## Complexity Tracking

No exceptions.
