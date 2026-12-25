# Feature Specification: Feasibility Spike

**Feature Branch**: `001-spike`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Feasibility spike for Package Intelligence, as described in section 15 of
docs/Package-Intelligence-Project.md. Four small checks (package data sources, search quality, memory
use, database), each with a clear pass or fail printout. The result is a short report in the terminal.
No UI. Use the local database. Keep everything in one src/spike/ folder and record the results in
spike/RESULTS.md."

## Clarifications

### Session 2026-12-23

- Q: What should a package's "size" mean when we collect it? → A: The unpacked size of the package
  itself, without its dependencies, for both PyPI and npm.
- Q: Which dependencies should count as a package's "direct dependencies"? → A: Only the ones that a
  normal install always brings in. Optional and development dependencies are left out.
- Q: What should happen to the 40 test packages in the database after the check finishes? → A: Keep
  them in a separate area called `spike`, and provide a simple command that deletes that area.

### Session 2026-12-25 (review against the live sources)

- Q: Is a vulnerability's ID enough? → A: No. Severity is needed too, because the risk score uses it.
  One known vulnerable version is checked as well, because few current versions have vulnerabilities.
- Q: What if a package has an owning organization but no listed people? → A: Save the organization. The
  maintainers field is missing only when both are absent.
- Q: Should one package that could not be collected also fail the database check? → A: No. The database
  check judges only the packages that were saved.

## User Scenarios & Testing *(mandatory)*

The user in every story is the developer, who must decide whether the project is safe to build as
designed.

### User Story 1 - Confirm the package data exists (Priority: P1)

The developer runs one check that collects information about 20 PyPI and 20 npm packages from the
public sources, and sees which needed fields are missing.

**Why this priority**: Every feature depends on this data. The search and database checks also reuse
the package summaries it collects.

**Independent Test**: Run only this check. It prints a count of packages collected, a list of missing
fields per source, and PASS or FAIL.

**Acceptance Scenarios**:

1. **Given** an internet connection, **When** the developer runs the check, **Then** it reports on all
   40 packages and prints PASS or FAIL.
2. **Given** a package lacks a needed field, **When** the check finishes, **Then** the report names the
   package, its ecosystem and the missing field.
3. **Given** a source refuses a request or cannot be reached, **When** the check runs, **Then** it
   reports which package and source failed, continues with the rest, and prints FAIL.
4. **Given** the check has completed, **When** the developer runs another check, **Then** the collected
   package data is reused without contacting the sources again.
5. **Given** good data was saved earlier, **When** a later run cannot collect a package, **Then** the
   failure is reported and the earlier copy of that package is kept.

---

### User Story 2 - Confirm search by meaning works (Priority: P2)

The developer runs one check that searches the 40 packages with five plain-English queries, and sees
whether sensible packages come back.

**Why this priority**: Searching by meaning is the main idea of the product. If it does not work, the
design has to change.

**Independent Test**: Run only this check using saved package data. It prints the top five results for
each query, whether an expected package was found, and PASS or FAIL.

**Acceptance Scenarios**:

1. **Given** saved package data, **When** the check runs, **Then** each query shows its top five
   packages in ranked order with a similarity score, and the rank of the first expected package among
   all saved packages.
2. **Given** an expected package is in the top five for at least four of the five queries, **When** the
   check finishes, **Then** it prints PASS.
3. **Given** expected packages are found for three queries or fewer, **When** the check finishes,
   **Then** it prints FAIL and names the queries that missed.

---

### User Story 3 - Confirm the database can store and search packages (Priority: P3)

The developer runs one check that stores the package data in the local database, runs one similarity
search, and sees whether it worked and how long it took.

**Why this priority**: The database holds everything the product shows, but the basic setup has
already been tested by hand, so the remaining risk is lower.

**Independent Test**: Run only this check with the local database started. It prints the number of
packages stored, the search results, the time taken, and PASS or FAIL.

**Acceptance Scenarios**:

1. **Given** the database is running, **When** the check runs, **Then** it stores every saved package, runs
   one similarity search, and prints the results and time taken.
2. **Given** the check has already run once, **When** it runs again, **Then** no duplicate packages are
   stored and no other data in the database is changed.
3. **Given** the database is stopped or its address is missing, **When** the check runs, **Then** it
   prints FAIL with a plain explanation of what to fix and never shows the password.
4. **Given** the check has finished, **When** the developer opens the database, **Then** the stored
   packages are visible in the `spike` area.
5. **Given** the `spike` area exists, **When** the developer runs the cleanup command, **Then** it lists
   what would be deleted and deletes nothing until the developer confirms with an explicit option.

---

### User Story 4 - Confirm the search model fits in memory (Priority: P4)

The developer runs one check that loads the search model, processes one text, and sees how much memory
was used.

**Why this priority**: This affects where the product can be hosted for free, not whether it can be
built.

**Independent Test**: Run only this check. It prints the highest memory used and PASS or FAIL.

**Acceptance Scenarios**:

1. **Given** the model is available, **When** the check runs, **Then** it prints the peak memory used
   in MB and the limit.
2. **Given** peak memory is under 1,024 MB, **When** the check finishes, **Then** it prints PASS,
   otherwise FAIL.

---

### User Story 5 - See one overall answer and keep a record (Priority: P5)

The developer runs all four checks together, sees one short summary, and has the results saved for
later decisions.

**Why this priority**: The individual checks already give the answers. This makes them easy to compare
and record.

**Independent Test**: Run everything with one command. A summary lists four results and an overall
answer, and the results document contains the same information.

**Acceptance Scenarios**:

1. **Given** all four checks pass, **When** the full run finishes, **Then** the summary shows four PASS
   lines and an overall PASS.
2. **Given** any check fails, **When** the full run finishes, **Then** the other checks still run, the
   overall result is FAIL, and the summary shows a fallback based on the project document.
3. **Given** a full run has finished, **When** the developer opens the results document, **Then** it
   shows the date, each result, the key measurements and any fallback needed.

### Edge Cases

- A package name does not exist or was renamed: report it as a failed package and continue.
- A package has an empty summary: report it as a missing field, and use the name and keywords for
  search.
- A source is slow or limits requests: wait briefly, retry a small number of times, then report it.
- A package has no known vulnerabilities: this is a valid answer, not a missing field.
- A vulnerability has no severity: report a warning.
- A source gives an empty value to mean "no dependencies": count it as zero, not as a missing field.
- Fewer than 40 packages were saved: the search and database checks use what is there and show a warning
  with the number.
- A package has no dependencies, or only optional or development ones: its count is zero, which is a
  valid answer, not a missing field.
- The search model cannot be downloaded: print FAIL with a plain explanation of the cause.
- A check needs saved package data that does not exist yet: say which check to run first.

## Requirements *(mandatory)*

### Functional Requirements

**Package data check**

- **FR-001**: The check MUST collect data for a fixed, written list of 20 PyPI and 20 npm packages that
  includes an expected answer for each of the five test queries.
- **FR-002**: For each package, the check MUST look for: name, latest version, summary, keywords,
  unpacked size, direct dependencies, maintainers (people or an owning organization), last release date,
  deprecation status and known vulnerabilities with their severity. Unpacked size means the size of the package's own files once unpacked, in MB,
  without its dependencies, measured the same way for both ecosystems. Direct dependencies means only
  those a normal install always brings in, not optional or development ones.
- **FR-003**: The check MUST report every missing field by package and ecosystem, plus a total for each
  field.
- **FR-004**: The check MUST pass only if every request succeeds, no source reports a rate limit, and
  name, latest version, summary, direct dependencies and last release date are present for all 40
  packages, and FR-023 is met. Other missing fields MUST be reported as warnings.
- **FR-005**: The check MUST pause between requests and retry failed requests a limited number of times.
- **FR-006**: The check MUST save the collected data so that the other checks can reuse it. The saved
  data contains maintainers' account names, so it MUST stay out of Git. Tests use small separate samples.
  If a package cannot be collected, its earlier saved copy, if any, MUST be kept.
- **FR-023**: The check MUST also look up one fixed, older package version known to be vulnerable, separately from
  the 40 sample packages, and MUST find at least one vulnerability with a severity for it.

**Search quality check**

- **FR-007**: The check MUST represent each package by its name, summary and keywords.
- **FR-008**: The check MUST run these five queries: "lightweight alternative to pandas", "Python
  equivalent of express", "HTTP client library", "date and time handling" and "web framework".
- **FR-009**: The expected packages for each query MUST be written down before the check is first run.
- **FR-010**: The check MUST pass only if an expected package is in the top five results for at least
  four of the five queries. It MUST also print the rank of the first expected package for each query.
  This rank is for information and does not change the result.

**Database check**

- **FR-011**: The check MUST read the database address from the private settings file and MUST NOT print
  the password.
- **FR-012**: The check MUST store every saved package in a separate area called `spike`, keep them there
  after it finishes, and MUST NOT change any other data.
- **FR-013**: The check MUST give the same stored result when run more than once.
- **FR-014**: The check MUST pass only if every saved package is stored and one similarity search returns
  five ranked results in under one second. The time covers only the search in the database, not
  preparing the query text.
- **FR-022**: A separate cleanup command MUST delete the `spike` area and nothing else. By default it
  MUST only show what would be deleted, and it MUST delete only when explicitly told to.

**Memory check**

- **FR-015**: The check MUST measure the peak memory of a separate run that loads the search model and
  processes one text.
- **FR-016**: The check MUST pass only if peak memory is under 1,024 MB.

**Reporting**

- **FR-017**: Each check MUST be runnable by itself and MUST end with one clear PASS or FAIL line.
- **FR-018**: One command MUST run all four checks, continue after a failure, and print a summary with
  an overall result.
- **FR-019**: A full run MUST save the date, results, key measurements and any needed fallback to the
  results document.
- **FR-020**: Error messages MUST say in plain English what went wrong and what to do next.
- **FR-021**: The pass or fail rules MUST be covered by automated tests that need no internet connection
  or running database.

### Key Entities

- **Sample package**: One of the 40 packages. Has an ecosystem, name and the fields listed in FR-002.
- **Test query**: A plain-English search with one or more expected packages.
- **Check result**: The outcome of one check: name, PASS or FAIL, key measurements, warnings and a
  fallback if it failed.
- **Results document**: The saved record of the latest full run.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The developer can get a clear PASS or FAIL for all four risks with one command.
- **SC-002**: A full run finishes in under 10 minutes, not counting the first download of the search
  model.
- **SC-003**: Data is collected, or a specific reason is given, for 100% of the 40 packages.
- **SC-004**: An expected package appears in the top five for at least four of the five queries, or the
  results show exactly which queries missed.
- **SC-005**: Every failed check comes with a written next step.
- **SC-006**: After reading the results document, the developer can decide whether to start the data
  foundation feature without running anything again.

## Assumptions

- The search model being tested is `all-MiniLM-L6-v2`, and the database is PostgreSQL with pgvector.
  They are named here because testing these exact choices is the purpose of the spike.
- The local database replaces the hosted one for this spike. Testing a hosted database, and access to
  it from scheduled jobs, is postponed until just before the scheduled jobs are built (milestone M7), as
  recorded in section 15 of the project document.
- The memory limit applies to loading the model and processing one text, not to a full web service.
- Maintainers are taken from the package registries. GitHub is not contacted, so no token is needed.
- The spike is throwaway code. Later features may reuse what was learned, but not depend on it.
- A failed check is a valid outcome. The spike is complete when all four checks have run and their
  results are recorded.

**Out of scope**: screens, web service, scheduled jobs, risk scores, final database tables, and loading
more than 40 packages.
