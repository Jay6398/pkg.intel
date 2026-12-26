# Feature Specification: npm Packages

**Feature Branch**: `005-npm-ingestion`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "M3: add npm ingestion using the same loader as PyPI. Load about 100 popular npm
packages into the database (metadata, direct dependencies with stub rows, maintainers, size, weekly downloads),
idempotently, and make them searchable by the existing plain-English search alongside PyPI, including
cross-ecosystem queries. Vulnerabilities and risk score are out of scope (M4)."

## Clarifications

### Session 2026-12-26

- Q: Should any mention of a language limit the results? → A: No. Only clear wording that asks for packages in
  that language, such as "Python equivalent of", "in Python" or "for Node".
- Q: If the ecosystem setting and the language in the query disagree, which wins? → A: The setting. The answer
  notes that the language in the query was ignored.

## User Scenarios & Testing *(mandatory)*

The user is a developer looking for a library, or the project's developer loading and checking the data.

### User Story 1 - Load popular npm packages (Priority: P1)

The project's developer uses the same loading command as for PyPI to store popular npm packages with their
details, dependencies and maintainers.

**Why this priority**: Nothing about npm can be searched or shown until it is stored.

**Independent Test**: Load 10 npm packages, then check what is stored for them.

**Acceptance Scenarios**:

1. **Given** the npm package list exists, **When** the loader runs for npm with a limit of 10, **Then** the top
   10 npm packages are fully stored, with progress shown and a final count.
2. **Given** an npm package depends on one that is not stored, **When** it is loaded, **Then** the missing one is
   added as an npm stub and linked.
3. **Given** one package cannot be collected, **When** the loader runs, **Then** it reports the package and the
   reason, carries on, and counts it as failed.
4. **Given** PyPI packages are stored, **When** npm packages are loaded, **Then** the PyPI data is unchanged.

---

### User Story 2 - Run it again safely (Priority: P2)

The developer reruns the loader to refresh data or to finish an interrupted run.

**Why this priority**: Repeatable loading is a project rule and later weekly refreshes depend on it.

**Independent Test**: Load the same npm packages twice and compare the counts.

**Acceptance Scenarios**:

1. **Given** npm packages are stored, **When** the same load runs again, **Then** no duplicate packages,
   dependency links or maintainers are created.
2. **Given** a package's dependencies or maintainers have changed, **When** it is reloaded, **Then** the stored
   links match the new ones.
3. **Given** a run was stopped part way, **When** it is run again, **Then** it completes without manual repair.

---

### User Story 3 - Search both ecosystems together (Priority: P3)

A developer searches in plain English and gets matching packages from PyPI and npm, and can tell which is which.

**Why this priority**: Searching both ecosystems in one place is the point of adding npm.

**Independent Test**: Prepare the stored packages, send "HTTP client library" and read the results.

**Acceptance Scenarios**:

1. **Given** packages from both ecosystems are prepared, **When** a query is sent, **Then** the closest matches
   from either come back, best first, and each says which ecosystem it is from.
2. **Given** the same name is stored in both ecosystems, **When** the query is only that name, **Then** both come
   first, followed by other close matches.
3. **Given** `express` is stored, **When** the query is "Python equivalent of express", **Then** `express` is not
   in the results and only PyPI packages are returned.
4. **Given** an npm name with a scope, such as `@babel/core`, **When** the query names it, **Then** it is
   recognised as that package.
5. **Given** packages from both ecosystems, **When** a query is sent with the ecosystem set to npm, **Then**
   only npm packages are returned.
6. **Given** the ecosystem is set to npm, **When** the query is "Python equivalent of express", **Then** only
   npm packages are returned and the answer says the language in the query was ignored.

### Edge Cases

- A query is a stored name plus another language, such as "express in Python": return the closest packages in
  that language's ecosystem.
- A query asks for two languages ("in Python or Node"): search both ecosystems.
- npm names that differ only by `.`, `-` or `_` (such as `lodash.debounce` and `lodash-debounce`) are different
  packages. The PyPI rule that treats them as one must not be applied to npm.
- A name exists in both ecosystems: they are two separate packages, never merged or linked to each other.
- A package has no summary, keywords, size or maintainers: store it and leave that value empty.
- Weekly downloads cannot be collected: store the package, leave the value empty and note it.
- A dependency is installed under another name (an alias): link the real package.
- A dependency points to a web address or a local file instead of a registry package: leave it out.
- A package depends on itself, or two depend on each other: store the links without looping.
- A listed package no longer exists: report it and carry on.

## Requirements *(mandatory)*

### Functional Requirements

**Package list**

- **FR-001**: The list file of popular packages MUST hold npm names as well as PyPI names, each ordered by
  popularity. The existing list command MUST build both, and MUST be able to rebuild one ecosystem while
  keeping the other's names as they are.
- **FR-002**: If the list for either ecosystem cannot be downloaded or is too short, the existing file MUST be
  left unchanged.

**Loading**

- **FR-003**: npm packages MUST be loaded by the same command as PyPI packages, with the same progress output,
  run records and failure handling. The developer MUST be able to load one ecosystem or both.
- **FR-004**: With no limit, the loader MUST load the top 100 of each chosen ecosystem.
- **FR-005**: For each npm package the loader MUST store the latest version, summary, keywords, unpacked size,
  direct dependencies and their number, maintainers, last release date, deprecation status and weekly downloads.
- **FR-006**: Direct dependencies MUST be those a normal install always brings in, as measured in the spike:
  regular dependencies and required peer dependencies, without optional or development ones.
- **FR-007**: A dependency that is not stored MUST be saved as a stub in the same ecosystem and linked. Stubs
  MUST NOT be fetched.
- **FR-008**: Loading again MUST update existing records and MUST NOT create duplicates. Each package MUST be
  saved completely or not at all.
- **FR-009**: npm packages and maintainers MUST be kept separate from PyPI ones, even when names match.

**Search**

- **FR-010**: The existing preparation command MUST prepare npm packages in the same way as PyPI packages.
- **FR-011**: Search MUST cover both ecosystems, order results only by closeness, and give each result's
  ecosystem.
- **FR-012**: Package names in queries MUST be recognised by each ecosystem's own naming rules, including npm
  scoped names.
- **FR-013**: A comparison query MUST leave out the named package, in every ecosystem that has that name.
- **FR-014**: When a query clearly asks for packages in a language ("Python equivalent of express", "… in
  Python", "… for Node"), results MUST come only from that language's ecosystem: Python means PyPI;
  JavaScript and Node mean npm. A language word that only describes the task, as in "JavaScript parser", MUST
  NOT limit the results. One accepted exception: "for <language>" at the end of a query limits the results, so
  "parser for JavaScript" shows npm only.
- **FR-015**: Search MUST accept an optional ecosystem setting (PyPI or npm) that limits results to it. With no
  setting and no language in the query, both are searched. Any other value MUST be refused with a plain reason. When the setting and the language in the
  query disagree, the setting MUST win and the answer MUST say that the language was ignored.

**Safety and quality**

- **FR-016**: Automated tests MUST cover npm loading and two-ecosystem search without contacting any package
  source.
- **FR-017**: Test queries about npm and cross-ecosystem needs MUST be written before the new search is first
  tried, and the existing PyPI queries MUST be run again.

### Key Entities

- **Package**: now from either ecosystem; gains weekly downloads for npm.
- **Dependency link**: always between two packages of the same ecosystem.
- **Maintainer**: belongs to one ecosystem.
- **Search result**: gains its ecosystem.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 95 of 100 npm packages are fully stored, and every other one is listed with a reason.
- **SC-002**: Loading 100 npm packages takes under 10 minutes.
- **SC-003**: A second run leaves the number of packages, links and maintainers unchanged, apart from real
  changes at the source.
- **SC-004**: For 5 npm packages chosen by hand, the stored version, dependencies, last release date and weekly
  downloads match the public package page.
- **SC-005**: For at least 8 of 10 npm and cross-ecosystem test queries, an expected package is in the first
  five results.
- **SC-006**: 95% of searches are answered in under 1 second with about 200 packages stored.

## Assumptions

- For npm, "popular" means most depended-on, from a free public ranked list saved in the project's list file.
  The most-downloaded list is mostly low-level helpers that nobody searches for.
- Weekly downloads are collected for npm only here. PyPI's weekly downloads stay empty.
- npm size is the package's own unpacked size, as for PyPI. A package that publishes none stays unknown.
- npm publishes no owning organisation in the same way PyPI does, so none is recorded.
- The tables designed earlier already hold everything npm needs.

**Out of scope**: vulnerabilities, risk scores, graphs, screens, the size, dependency and freshness filters, usage counting, on-demand add,
scheduled jobs and loading more than about 100 packages per ecosystem.
