# Feature Specification: Data Foundation

**Feature Branch**: `003-data-foundation`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Set up the database and load about 100 popular PyPI packages. Create the tables
from section 8 of docs/Package-Intelligence-Project.md. For each package store summary, size, direct
dependencies, maintainers and last release date. Missing dependencies become stub rows. The loader must be
repeatable without duplicates, report progress and accept a limit option. Put all code under src/. npm,
vulnerabilities, embeddings and search are out of scope."

## Clarifications

### Session 2026-12-25

- Q: Should the automated tests use a real local database, separate from the development one? → A: Yes. A
  separate test database that the tests may empty. Package sources are still faked.
- Q: How should the list of popular packages be created? → A: A command, run by hand, downloads the public
  ranked list and saves the top 1,500 names to a file kept in Git.
- Q: How many packages should the loader load when no limit is given? → A: The top 100. A larger limit, up to
  the whole list, loads more. The default is kept in the settings file.
- Q: What happens to a stored package that later drops off the popular list? → A: It stays as it is, still
  marked curated and not refreshed by the loader. The cleanup feature will decide what to do with it.
- Q: What should a repeat run do for a package with no new version? → A: Fetch its details and update anything
  that changed, such as maintainers or deprecation, but do not measure its size again.

## User Scenarios & Testing *(mandatory)*

The user in every story is the developer, who needs real package data stored before search, risk scores and
graphs can be built.

### User Story 1 - Create the database structure (Priority: P1)

The developer runs one command on an empty database and gets every table in the project's data model.

**Why this priority**: Nothing can be stored until the tables exist.

**Independent Test**: Run the command on an empty database. All tables of the data model are present and empty.

**Acceptance Scenarios**:

1. **Given** an empty database, **When** the developer runs the setup command, **Then** every table in
   section 8 of the project document exists.
2. **Given** the tables already exist, **When** the command runs again, **Then** nothing is changed or lost.
3. **Given** the database already holds things this project did not create, **When** the command runs,
   **Then** they are left as they were.
4. **Given** the database is stopped or its address is missing, **When** the command runs, **Then** it says
   what to fix and never shows the password.

---

### User Story 2 - Load popular packages (Priority: P2)

The developer runs one command that loads popular PyPI packages with their details, dependencies and
maintainers, and can watch it work.

**Why this priority**: This is the data every later feature reads.

**Independent Test**: Run the loader with a limit of 10. Ten packages are stored with their details, their
dependencies are linked, and the output shows each step and a final count.

**Acceptance Scenarios**:

1. **Given** the tables exist, **When** the loader runs with a limit of 10, **Then** exactly 10 packages from
   the top of the list are fully stored.
2. **Given** a package depends on one that is not stored, **When** it is loaded, **Then** the missing one is
   added as a stub (ecosystem and name only) and linked.
3. **Given** a stub, **When** that package is later loaded in full, **Then** the same record is completed and
   its links are kept.
4. **Given** one package cannot be collected, **When** the loader runs, **Then** it reports the package and
   the reason, carries on, and counts it as failed in the summary.
5. **Given** a run is in progress, **Then** the output shows which package is being handled and how many of
   the total are done.

---

### User Story 3 - Run it again safely (Priority: P3)

The developer reruns the loader to refresh data or to finish an interrupted run.

**Why this priority**: Weekly refreshes later depend on it, but a first load is useful without it.

**Independent Test**: Run the loader twice with the same limit and compare the counts.

**Acceptance Scenarios**:

1. **Given** packages are already stored, **When** the same load runs again, **Then** no duplicate packages,
   dependency links or maintainers are created.
2. **Given** a package's dependencies or maintainers have changed, **When** it is reloaded, **Then** the
   stored links match the new ones.
3. **Given** a run was stopped part way, **When** it is run again, **Then** it completes without manual repair.
4. **Given** a stored package cannot be collected on a later run, **Then** its earlier data is kept.
5. **Given** a stored package has no new version, **When** it is loaded again, **Then** changed details are
   updated and its size is not measured again.
6. **Given** a run has ended, **Then** a record of it shows when it ran, how many packages were updated and
   whether it succeeded.

### Edge Cases

- A dependency is written with different capitals or with `-`, `_` or `.`: these are one package.
- A dependency appears more than once for different systems: store one link.
- A package depends on itself, or two packages depend on each other: store the links without looping.
- A package has no dependencies, or only optional ones: the count is zero, not missing.
- A package has an owning organisation: record it as a maintainer, marked as an organisation, alongside any
  listed people.
- A package has no summary or its size cannot be measured: store it and leave that value empty.
- A listed package no longer exists: report it and carry on.
- A stored package is no longer on the list, or is beyond the limit: leave it unchanged.
- The limit is larger than the list: load the whole list. A limit below 1 is rejected.

## Requirements *(mandatory)*

### Functional Requirements

**Database**

- **FR-001**: A setup command MUST create every table in section 8 of the project document, including those
  that later features will fill.
- **FR-002**: Every change to the tables MUST be a recorded, repeatable step, never a manual edit.
- **FR-003**: A package MUST be unique by ecosystem and normalised name.
- **FR-004**: Deleting a package MUST also delete the records that belong only to it, as section 8 describes.

**Package list**

- **FR-005**: The packages to load MUST come from a list file of popular PyPI packages, ordered by popularity
  and kept in Git.
- **FR-022**: A command, run by hand, MUST download the public ranked list and save its top 1,500 names to that
  file. If the download fails or returns too little, the existing file MUST be left unchanged.
- **FR-006**: The loader MUST accept a limit and load only that many packages from the top of the list. With
  no limit it loads the top 100. This default MUST be kept in the settings file.

**Stored data**

- **FR-007**: For each listed package the loader MUST store the latest version, summary, unpacked size, direct
  dependencies, number of direct dependencies, maintainers, last release date and deprecation status.
- **FR-008**: Size and direct dependencies MUST be measured as in the spike: the package's own files without
  its dependencies, and only dependencies a normal install always brings in.
- **FR-009**: A dependency that is not stored MUST be saved as a stub and linked. Stub dependencies MUST NOT
  be fetched.
- **FR-010**: Each listed package MUST be marked as curated and have one usage record with zero views. A
  later run MUST NOT delete or unmark a stored package because it is missing from the list or beyond the limit.
- **FR-011**: Each stored package MUST record how many stored packages depend on it.

**Loading behaviour**

- **FR-012**: Running the loader again MUST update existing records and MUST NOT create duplicates.
- **FR-023**: For a stored package with no new version, the loader MUST still update changed details and MUST
  keep the stored size without measuring it again. If no size is stored yet, it MUST try to measure it.
- **FR-013**: Each package MUST be saved completely or not at all.
- **FR-014**: A failed package MUST be reported with its reason, MUST NOT stop the run and MUST NOT erase
  earlier data.
- **FR-015**: The loader MUST show progress and end with counts of loaded, failed and stub packages.
- **FR-016**: Each run MUST be recorded with its start, end, number of packages updated and outcome.
- **FR-017**: The loader MUST pause between requests, retry a limited number of times and identify itself.

**Safety and quality**

- **FR-018**: The database address MUST be read from the private settings file and never printed.
- **FR-019**: Error messages MUST say in plain English what went wrong and what to do next.
- **FR-020**: Automated tests MUST cover the loading rules without contacting any package source. Tests of
  stored data MUST use a real local test database that is separate from the development database.
- **FR-021**: Tests MUST refuse to run against the development database, and MUST say what to set up if the
  test database is missing or stopped.

### Key Entities

The full model is in section 8 of the project document. This feature fills these:

- **Package**: one PyPI package, either full or a stub.
- **Dependency link**: one package directly depending on another.
- **Maintainer** and **maintainer link**: who looks after a package.
- **Usage record**: view counts for a package, starting at zero.
- **Load run**: the record of one run of the loader.

Vulnerability, fetch job and cleanup run records are created but left empty.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: From an empty database, the developer has tables and 100 loaded packages with two commands.
- **SC-002**: Loading 100 packages takes under 10 minutes.
- **SC-003**: At least 95 of 100 packages are fully stored, and every other one is listed with a reason.
- **SC-004**: A second run leaves the number of packages, links and maintainers unchanged, apart from real
  changes at the source.
- **SC-005**: For 5 packages chosen by hand, the stored version, dependencies and last release date match the
  public package page.
- **SC-006**: Every dependency of a stored full package is linked to a package or a stub.

## Assumptions

- "Popular" means most downloaded, taken from the public ranked list named in section 6 of the project
  document and saved as a file in the project, so runs are repeatable.
- Running the list command on a schedule is a later feature.
- Size is the package's own size only. Whether "lighter" should also count dependencies (the open question in
  section 15) is left to the dependency graph feature.
- Embedding, risk score and weekly downloads stay empty in this feature.
- The local database server is used, as in the spike, with a second database for tests. A hosted database is tested before the scheduled jobs.
- New code goes under `src/`. It does not depend on the spike code, which is throwaway, but reuses what the
  spike learned.

**Out of scope**: npm, vulnerabilities, embeddings, search, risk scores, graphs, screens, web service,
scheduled jobs, on-demand add and cleanup.
