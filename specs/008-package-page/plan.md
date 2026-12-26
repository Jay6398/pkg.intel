# Implementation Plan: Package Page

**Branch**: `008-package-page` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

## Summary

The Streamlit app gains a second view, chosen by the page address. A new API answer gives a package's facts,
maintainers, vulnerabilities and similar packages; the existing graph answers supply the two graph views. The
graph is drawn with ordinary HTML. Reasons are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 in `.venv`; the code must still run on 3.11

**Primary Dependencies**: The ones already installed. Nothing new.

**Storage**: The existing local PostgreSQL. No migration.

**Testing**: pytest and Streamlit's `AppTest`; layout and keyboard use checked in a browser

**Target Platform**: Windows 11, PowerShell, a current browser

**Project Type**: Web app in front of a web API

**Performance Goals**: 95% of package pages show their facts within 2 seconds

**Constraints**: The page reads only through the API. Colours come only from CSS variables. Streamlit removes SVG
drawings from page HTML.

**Scale/Scope**: About 200 full packages and 535 stubs; a graph view draws at most 40

## Constitution Check

*Checked before research and again after design. Result: pass.*

| Principle | Result | How the plan meets it |
|---|---|---|
| I. Simple Python | Pass | Small functions; a column layout; no new library |
| II. Modular | Pass | Reads in `db`, assembly in a new `details` module, `ui` only calls the API |
| III. Tested | Pass | Tests for the reads, the endpoint, the layout, the HTML and the page |
| IV. Database first | Pass | No outside calls or writes. Risk always shown with reasons |
| V. Secrets and deletion | Pass | Nothing deleted; fixed error sentences |
| VI. Design system | Pass | Both themes, CSS variables only, number + label + colour |
| VII. One feature at a time | Pass | The search page is merged |
| Free tools only | Pass | Nothing added |

`details` is a module the constitution does not list. It keeps package-page logic out of `api` and `ui`.

## Project Structure

```text
specs/008-package-page/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/api.md, contracts/page.md
└── checklists/requirements.md
```

New files are marked `+`, changed files `~`.

```text
src/
├── config.py                  ~ GRAPH_DRAW_LIMIT = 40, SIMILAR_COUNT = 3
├── db/package_store.py        + one package, its maintainers and vulnerabilities
├── details/__init__.py        +
├── details/service.py         + finds the package and puts its facts together
├── search/engine.py           ~ similar()
├── graph/service.py           ~ blast radius also returns its links
├── api/app.py                 ~ GET /packages/{ecosystem}/{name}
├── ui/
│   ├── app.py                 ~ theme, top bar, choose the view
│   ├── search_view.py         + the search view, moved out of app.py
│   ├── package_view.py        + the package view
│   ├── package_parts.py       + HTML for tiles, score, vulnerabilities, maintainers, similar
│   ├── graph_layout.py        + which packages are drawn, and where
│   ├── graph_html.py          + turns a layout into HTML
│   ├── links.py               + page addresses
│   ├── components.py          ~ a card's name links to its page
│   ├── api_client.py          ~ package(), graph(), blast_radius()
│   ├── theme.py               ~ loads both style files
│   └── package.css            + styles for the package view
└── tests/                     + tests for each new file; ~ existing page and theme tests
```

**Structure Decision**: The search view moves out of `app.py` so each view has its own file. The folder is not
called `pages`, because Streamlit treats that name specially.

## How the parts fit together

1. A search card's name links to `?package=pypi/httpx&q=...`.
2. `app.py` sees `package` in the address and runs `package_view`; otherwise `search_view`.
3. The view asks for the facts, the graph and the blast radius separately, so one failure leaves the rest.
4. "Back to results" links to the address without `package`, and the search runs again.

## Order of work

1. Database reads, `details`, the endpoint, the client.
2. Routing, card links and the facts (User Story 1).
3. Vulnerabilities and maintainers (User Story 2).
4. Layout, graph views and lists (User Story 3).
5. Similar packages (User Story 4).
6. Both themes, narrow screen, keyboard, contrast, timing, documents.

## Risks

- Following a link starts a fresh visit. The address carries what is needed, and the theme comes from its cookie.
- A dense graph can be hard to read even at 40. The list is always there.
- The rotated lines depend on fixed box sizes, so long names are cut short in the drawing, with the full name as a
  tooltip and in the list.

## Decisions to record

- `docs/design.md`: graph drawn in HTML, no optional lines.
- `docs/Package-Intelligence-Project.md`: the endpoint, the page and the first run's results.
- `README.md`: the package page.

## Complexity Tracking

No exceptions.
