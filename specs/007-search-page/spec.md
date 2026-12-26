# Feature Specification: Search Page

**Feature Branch**: `007-search-page`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Streamlit search page (first part of milestone M6): a user types a plain-English
query and sees result cards with ecosystem, name, summary, install size, direct dependency count, and risk
score with its reasons; dark (default) and light theme with a toggle, following docs/design.md; shows when data
was last updated; handles no-match, loading and API-unavailable states. The package page, graph and blast radius
are out of scope (a later feature)."

## Clarifications

### Session 2026-12-26

- Q: Which update should the date in the page header show? → A: The older of the latest package-details load and the latest risk check, counting partial runs but not failed ones.
- Q: How should a result card show the reasons behind its risk score? → A: A "Why this score" line on each card opens to list all the reasons.
- Q: Should the page address keep the current search, so that refreshing or sharing the link runs it again? → A: Yes, it keeps the query and the PyPI or npm choice.

## User Scenarios & Testing *(mandatory)*

The user is a developer looking for a library.

### User Story 1 - Search and compare packages (Priority: P1)

A developer describes what they need and sees matching packages as cards, with enough on each to choose between
them.

**Why this priority**: This is the first screen of the product. It is useful on its own.

**Independent Test**: With prepared packages, type "HTTP client library" and read the cards.

**Acceptance Scenarios**:

1. **Given** the page is open, **When** the developer searches, **Then** cards appear best match first, each
   with ecosystem, name, summary, install size, number of direct dependencies, time since the last release and
   risk.
2. **Given** a card with a risk score, **Then** it shows the number, the label LOW, MED or HIGH, and a colour,
   and a "Why this score" line on the card opens to list every reason.
3. **Given** a value is not known (size, summary, dependency count, release date or score), **Then** the card
   says it is unknown and never shows zero.
4. **Given** the developer chooses PyPI or npm, **When** they search, **Then** only that ecosystem is shown.
5. **Given** the search left a package out, for example "alternative to requests", **Then** the page says which
   one and why.
6. **Given** a search was made, **When** the page is refreshed or its link is opened again, **Then** the same
   query and PyPI or npm choice are filled in and the search runs.

---

### User Story 2 - Understand why there are no results (Priority: P2)

The developer always knows whether the page is working, found nothing, or cannot search.

**Why this priority**: A blank or broken page looks the same as "no such package" and destroys trust.

**Independent Test**: Search for something no package does, then stop the search service and search again.

**Acceptance Scenarios**:

1. **Given** a search is running, **Then** the page shows that it is working.
2. **Given** nothing matches well, **Then** the page says so and shows no cards.
3. **Given** the search service is not running or does not answer in time, **Then** the page says search is
   unavailable, keeps the typed query, and lets the developer try again.
4. **Given** the service reports a problem, such as no prepared packages, **Then** its plain explanation is shown.
5. **Given** an empty or too long query, **Then** the page says what a query must be.

---

### User Story 3 - See how fresh the data is (Priority: P3)

The developer sees when the package data was last updated.

**Why this priority**: Size and risk are only worth as much as their age.

**Independent Test**: Load data, open the page and compare the date shown with the load.

**Acceptance Scenarios**:

1. **Given** package details were loaded and risk was checked, **When** the page opens, **Then** the header
   shows the older of the two latest dates.
2. **Given** that date cannot be found out, **Then** the header says it is unknown.

---

### User Story 4 - Choose dark or light (Priority: P4)

The developer switches the look of the page.

**Why this priority**: Required by the design, but search works without it.

**Independent Test**: Open the page, switch theme, refresh.

**Acceptance Scenarios**:

1. **Given** a first visit, **Then** the page is dark, whatever the device is set to.
2. **Given** results are on screen, **When** the theme is switched, **Then** every element changes colour and
   the query and results stay.
3. **Given** light was chosen, **When** the page is refreshed, **Then** it is still light.

### Edge Cases

- A name or summary contains markup or code: it is shown as plain text and never run.
- A very long name, summary or list of reasons: the card stays readable and nothing overflows.
- A screen narrower than 700px: one column of cards and a smaller headline.
- Search is pressed with an empty box: the page says what a query must be. Opening the page with no query
  shows no message.
- A second search is made: the old cards and messages are replaced.
- A saved theme value that is not recognised: the page is dark.
- A query or ecosystem taken from the address is checked like typed input. An unknown ecosystem means All.
- A partly successful update run counts. A failed or unfinished run does not.
- One of the two updates has never run: the date is unknown.

## Requirements *(mandatory)*

### Functional Requirements

**Searching**

- **FR-001**: The page MUST offer one search box with a Search button. Pressing Enter MUST also search.
- **FR-002**: The developer MUST be able to choose All (default), PyPI or npm. Choosing one MUST search at once
  with the last submitted query.
- **FR-002a**: The page address MUST keep the current query and ecosystem choice, so that a refresh or a shared
  link runs the same search.
- **FR-003**: Results MUST be shown in the order the search gives them, with the number of matches.
- **FR-004**: Each card MUST show ecosystem, name, summary, install size, direct dependency count, time since
  the last release and risk.
- **FR-005**: Risk MUST be shown as number, label and colour. Each scored card MUST have a "Why this score"
  line, closed at first, that opens to list all the reasons by mouse, keyboard or touch. A package with no score
  MUST be marked as not scored.
- **FR-006**: Unknown values MUST be labelled as unknown.
- **FR-007**: The page MUST show the explanation that comes with a search, such as packages left out.
- **FR-008**: All text from package sources MUST be shown as plain text.

**States**

- **FR-009**: The page MUST show distinct states for: before the first search, searching, results, no good
  match, a refused query, and search unavailable.
- **FR-010**: The page MUST give up on a search after 30 seconds and show it as unavailable.
- **FR-011**: Error messages MUST be in plain English with no addresses, passwords or internal details.

**Freshness**

- **FR-012**: The header MUST show the older of two dates: the latest package-details load and the latest risk
  check. Partly successful runs count, failed and unfinished runs do not. If either date is missing, the header
  MUST say it is unknown.

**Look**

- **FR-013**: The page MUST follow `docs/design.md` and the search mockups, for the parts in scope.
- **FR-014**: Dark MUST be the default. A header toggle MUST switch to light, keep the query and results, and
  be remembered on the next visit.
- **FR-015**: Users MUST see only one theme control.
- **FR-016**: Buttons and controls MUST have visible focus outlines and accessible labels, text MUST meet a
  4.5:1 contrast in both themes, and reduced-motion settings MUST be respected.

**Quality**

- **FR-017**: Automated tests MUST cover the cards, the states and the theme choice without contacting any
  package source.

### Key Entities

- **Search result**: a package with its ecosystem, summary, size, dependency count, last release and risk
  (score, label and reasons).
- **Search answer**: the results and any explanation.
- **Data update**: a run that loaded package details or checked risk, with when it finished and how it ended.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A first-time user gets results within 30 seconds of opening the page, without instructions.
- **SC-002**: Once the app has started, 95% of searches show their cards within 2 seconds.
- **SC-003**: 100% of cards with a score show number, label and reasons.
- **SC-004**: Each state in FR-009 can be produced on demand and is recognisable from its message.
- **SC-005**: In both themes, every element follows the theme and all text meets 4.5:1 contrast.
- **SC-006**: The page is usable at 360px wide with no sideways scrolling of the page.

## Assumptions

- Search itself (ordering, comparisons, the no-match cut-off) stays as built. The page only presents it.
- The search answer does not yet include the last release date, and nothing yet reports the last update.
  This feature adds both.
- Time since the last release is included because the mockup shows it on every card.
- The All, PyPI and npm chips are included because search already supports them.
- A search shows up to 10 matches, the number search gives by default, with no paging.
- The app runs locally. Deployment comes later.

**Out of scope**: the package page, dependency graph and blast radius; the size, dependency and release filter
chips; the sort menu; the Trending and About pages; adding a package on demand; the count of tracked packages;
searches counted as usage.
