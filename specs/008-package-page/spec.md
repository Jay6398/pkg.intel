# Feature Specification: Package Page

**Feature Branch**: `008-package-page`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Package page (second part of milestone M6): from a search result a user opens a
page for one package that shows its details (version, summary, size, direct dependency count, last release, risk
score with reasons), maintainers, open vulnerabilities, a dependency graph and the blast radius, in both themes,
following docs/design.md and the package mockups."

## Clarifications

### Session 2026-12-26

- Q: Should the dependency graph be a picture you can click, or one you can also move around? → A: A fixed layout: clicking a package opens its page, with no dragging or zooming.
- Q: Should the drawing show one direction at a time, or both sides at once? → A: One direction at a time, switched by the "Depends on" and "Depended on by" tabs.
- Q: Which packages should "Similar, but different" show? → A: The 3 closest in meaning, above the same cut-off search uses.

## User Scenarios & Testing *(mandatory)*

The user is a developer deciding whether to use a library.

### User Story 1 - Open a package and judge it (Priority: P1)

A developer opens a package from the search results and sees the facts needed to judge it.

**Why this priority**: Everything else on the page builds on it, and it is useful on its own.

**Independent Test**: Search, open a result, read the page, go back.

**Acceptance Scenarios**:

1. **Given** search results, **When** a package is opened, **Then** its page shows name, ecosystem, latest
   version, summary, install size, direct dependency count, time since the last release and the risk score.
2. **Given** a scored package, **Then** all five parts of the score are shown, each with its reason and how much
   it adds.
3. **Given** the page, **When** "Back to results" is chosen, **Then** the same query, ecosystem choice and
   results come back.
4. **Given** the page, **Then** the install command for its ecosystem can be copied.
5. **Given** a link to a package page, **When** it is opened or refreshed, **Then** the same package is shown.
6. **Given** a value is not known, **Then** it is labelled unknown and never shown as zero.

---

### User Story 2 - Check vulnerabilities and maintainers (Priority: P2)

The developer checks for open security problems and who looks after the package.

**Why this priority**: These decide whether a package is safe to adopt.

**Independent Test**: Open a package with a known open vulnerability and one without.

**Acceptance Scenarios**:

1. **Given** open vulnerabilities, **Then** each shows its identifier, severity and fixed version.
2. **Given** the latest version was checked and none are open, **Then** the page says none are known.
3. **Given** the latest version has not been checked, **Then** the page says it has not been checked, never that
   there are none.
4. **Given** maintainers are known, **Then** their account names are listed, and an owning organisation is
   marked as one.

---

### User Story 3 - See what it depends on and what depends on it (Priority: P3)

The developer sees what adopting the package brings in, and how far a problem in it would spread.

**Why this priority**: This is what sets the product apart, and the answers already exist.

**Independent Test**: Open `requests`, then `idna`, and compare both views with the stored links.

**Acceptance Scenarios**:

1. **Given** the page, **Then** "Depends on" shows the package with what it needs, up to 3 levels, and the
   developer can show 1, 2 or 3 levels.
2. **Given** "Depended on by" is chosen, **Then** the stored packages that need it are shown with how many there
   are in total and how many directly, and a note that only stored packages are counted.
3. **Given** a graph, **Then** the same packages are also available as a list.
4. **Given** a package in the graph or list, **When** it is chosen, **Then** its own page opens.
5. **Given** more levels or more packages exist than are drawn, **Then** the page says so.
6. **Given** a package whose dependencies are not known, **Then** the page says unknown, not "no dependencies".

---

### User Story 4 - Compare with similar packages (Priority: P4)

The developer sees a few similar packages with their size, dependency count and risk.

**Why this priority**: Helpful for choosing, but the page answers its main question without it.

**Independent Test**: Open `httpx` and read the similar packages.

**Acceptance Scenarios**:

1. **Given** similar packages exist, **Then** the 3 closest in meaning from the same ecosystem are shown (fewer if
   fewer pass the cut-off), never the package
   itself, and each opens its own page.
2. **Given** none is close enough, **Then** the page says no similar package was found.

### Edge Cases

- The address names a package that is not stored: the page says it is not tracked and offers the way back.
- The package is known by name only: the page says its details are not loaded, and shows only what depends on it.
- Scoped npm names, such as `@babel/core`, open correctly.
- A very large tree, for example 179 dependencies: the drawing stays readable and the list holds them all.
- Two packages need each other: each appears once.
- One section cannot be loaded: it says so, and the other sections still appear.
- Text from package sources contains markup: it is shown as plain text.
- A narrow screen: sections stack in one column with no sideways scrolling.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Each search result MUST open its package page.
- **FR-002**: The page address MUST identify the ecosystem and name, so it survives a refresh and can be shared.
- **FR-003**: "Back to results" MUST restore the earlier query, ecosystem choice and results.
- **FR-004**: The page MUST show name, ecosystem, latest version, summary, install size, direct dependency
  count, time since the last release and risk.
- **FR-005**: Risk MUST be shown as number, label and colour, with all five parts, their reasons and points.
- **FR-006**: The page MUST show the install command and copy it on request.
- **FR-007**: The page MUST list open vulnerabilities with identifier, severity and fixed version, and MUST tell
  apart "none known", "not checked" and "no fixed version yet".
- **FR-008**: The page MUST list maintainers' public account names and mark an organisation.
- **FR-009**: The page MUST show the dependency graph to 3 levels and the packages that depend on this one, one
  direction at a time, switched by two tabs. "Depends on" is shown first. The 40-package limit applies to each.
- **FR-010**: The graph MUST be a fixed layout with no dragging or zooming. It MUST draw at most 40 packages, nearest first, say when more exist, and offer every
  package as a list.
- **FR-011**: Every package in the graph, list and similar packages MUST open its own page.
- **FR-012**: The page MUST show the 3 stored packages of the same ecosystem closest in meaning, closest first,
  leaving out the package itself and any below the cut-off search uses. Size and risk MUST NOT change the order.
- **FR-013**: Not tracked, not loaded, loading and unavailable MUST each have a plain message with no addresses
  or internal details.
- **FR-014**: The page MUST follow `docs/design.md` and the package mockups for the parts in scope, in both
  themes, with the theme kept from the search page.
- **FR-015**: Every control MUST work by keyboard with a visible focus outline, and text MUST meet 4.5:1
  contrast.
- **FR-016**: Viewing a package MUST read only stored data. Nothing is fetched from outside.
- **FR-017**: Automated tests MUST cover the sections, the states and the navigation without contacting any
  package source.

### Key Entities

- **Package**: name, ecosystem, latest version, summary, size, dependency count, last release, risk and whether
  it is fully loaded.
- **Vulnerability**: identifier, severity and fixed version, for the checked version.
- **Maintainer**: a public account name, or an organisation.
- **Dependency link**: one package needs another.
- **Similar package**: a package close in meaning, with size, dependency count and risk.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer gets from a search result to the package's risk reasons in one click.
- **SC-002**: 95% of package pages show their facts within 2 seconds.
- **SC-003**: For 5 packages per ecosystem, every value on the page matches the stored data.
- **SC-004**: All stored packages open without an error.
- **SC-005**: In both themes all text meets 4.5:1 contrast.
- **SC-006**: The page is usable at 360px wide with no sideways scrolling of the page.

## Assumptions

- Only the latest version is stored, so no version history is shown.
- Optional dependencies are not stored. The dashed "optional" lines in the mockup are left out.
- The install command and similar packages are included because the mockup shows them.
- "Similar" means close in meaning, the same measure and cut-off search uses.
- The short sentence beside the score says only what the score's parts support.
- The app runs locally. Deployment comes later.

**Out of scope**: adding or loading a package on demand; counting views; version history; comparing packages
side by side; deployment.
