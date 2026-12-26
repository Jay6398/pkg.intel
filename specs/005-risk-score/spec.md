# Feature Specification: Vulnerabilities, Dependency Links and Risk Score

**Feature Branch**: `006-risk-score`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "M4: vulnerabilities, dependency edges and risk score. Fetch known vulnerabilities for stored PyPI and npm packages from OSV.dev and store them; make sure direct dependency edges are complete for both ecosystems; compute a 0-100 risk score with plain-English reasons using the weights in section 11 of docs/Package-Intelligence-Project.md, kept in one config file."

## Clarifications

### Session 2026-12-26

- Q: Should a serious open vulnerability force the score up? → A: Yes. An open critical one makes the score at least 67, an open high one at least 34, and the reason says so.
- Q: How old is a fully stale last release? → A: No risk up to 1 year, rising steadily to full at 3 years.
- Q: How does the number of maintainers count? → A: One is full risk, two is half, three or more is none; an
  organisation-owned package is none.
- Q: How do several open vulnerabilities add up? → A: Points by severity (critical 35, high 25, medium or unknown
  15, low 5), added and capped at 35.
- Q: What dependency tree is maximum risk? → A: 50 packages or 5 levels; each is scaled up to its limit and the two
  are averaged.
- Q: What if the dependency service has no tree for a new release yet? → A: Use the newest earlier version it
  knows, and say so in the reason.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Know which packages have open vulnerabilities (Priority: P1)

The developer runs one command that collects the known vulnerabilities for every stored package, for the version
that is current. Each one records how severe it is and, where published, which version fixes it.

**Why this priority**: Vulnerabilities are the largest part of the risk score and the most useful fact on their own.

**Independent Test**: Load a package whose current version has a known vulnerability and one that has none, run the
command, and check that only the first has vulnerabilities stored.

**Acceptance Scenarios**:

1. **Given** loaded packages from both ecosystems, **When** the command runs, **Then** each package's open
   vulnerabilities are stored with their severity, and a summary says how many packages were checked and how many
   vulnerabilities are new.
2. **Given** the command has already run, **When** it runs again with nothing changed at the source, **Then** no
   duplicates appear and it reports no new vulnerabilities.
3. **Given** a stored vulnerability that no longer applies (fixed by a newer release, or withdrawn), **When** the
   command runs, **Then** it is removed.
4. **Given** the source cannot be reached, **When** the command runs, **Then** stored vulnerabilities stay as they
   were and the failure is reported.

---

### User Story 2 - See a risk score with its reasons (Priority: P1)

Every fully loaded package gets a score from 0 (low risk) to 100 (high risk), with plain-English reasons, one for
each part of the score.

**Why this priority**: It is the point of the milestone and what later screens show.

**Independent Test**: Score a package with known facts (for example one maintainer, no release for three years,
deprecated) and compare the score and reasons with a hand calculation.

**Acceptance Scenarios**:

1. **Given** a loaded package, **When** scores are calculated, **Then** it has a score from 0 to 100 and a reason
   for each of the five parts.
2. **Given** a part of the score cannot be measured, **When** the score is calculated, **Then** the reasons say so
   and the package is not treated as risk-free for that part.
3. **Given** a stub package (name only), **When** scores are calculated, **Then** it gets no score.
4. **Given** the weights or thresholds are changed in the config file, **When** scores are recalculated, **Then**
   the new values are used without any other change and without fetching anything.

---

### User Story 3 - See risk in search results (Priority: P2)

Search results show each package's score, a label (low, medium or high) and the reasons.

**Why this priority**: It makes the score visible before the screens exist (M6).

**Independent Test**: Search for a loaded, scored package and check the result carries score, label and reasons.

**Acceptance Scenarios**:

1. **Given** scored packages, **When** the developer searches, **Then** each result shows score, label and reasons.
2. **Given** a package that has not been scored, **When** it appears in results, **Then** it is shown as not scored,
   never as zero.

### Edge Cases

- The same vulnerability is published under several identifiers: it counts once.
- A vulnerability has no stated severity: it is counted as medium, and the reason says severity is unknown.
- A package's dependency list is unknown (some PyPI packages do not publish it): depth is reported as unknown,
  not as zero.
- A package publishes no release date or no maintainers: that part is reported as unknown.
- A package is owned by an organisation: it is not counted as a single maintainer.
- Scores are calculated before vulnerabilities were ever checked: the reason says "not checked", not "none".

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST collect known vulnerabilities for the current version of every fully loaded package
  in both ecosystems.
- **FR-002**: Each vulnerability MUST record its identifier, severity (low, medium, high, critical or unknown),
  affected versions, fixed version and publication date, where published.
- **FR-003**: Repeat runs MUST NOT create duplicates, MUST remove vulnerabilities that no longer apply, and MUST
  record each run with its count of new vulnerabilities.
- **FR-004**: A failed lookup MUST NOT delete or change what is stored for that package.
- **FR-005**: Direct dependency links MUST be stored for every fully loaded package whose dependencies are
  published, in both ecosystems, and each gap MUST be reported.
- **FR-006**: The system MUST calculate a score from 0 to 100 from open vulnerabilities (35%), maintainer
  concentration (20%), staleness (20%), dependency depth (15%) and deprecation (10%). The score is rounded to a
  whole number before the minimums and labels apply.
- **FR-006a**: An open critical vulnerability MUST make the score at least 67 (high), and an open high one at least
  34 (medium). The vulnerability reason MUST say when this raised the score.
- **FR-006b**: Each part MUST be measured as follows:
  - Vulnerabilities: critical 35 points, high 25, medium or unknown 15, low 5, added and capped at 35.
  - Maintainers (20 points): one is all, two is half, three or more is none. Organisation-owned is none.
  - Staleness (20 points): none up to 1 year since the last release, rising steadily to all at 3 years.
  - Depth (15 points): packages in the tree scaled 0 to 50 and levels scaled 0 to 5, each capped, then averaged.
    A package with no dependencies scores none. Direct dependencies are level 1.
  - Deprecation (10 points): all if marked deprecated, otherwise none.
- **FR-007**: Every score MUST come with a plain-English reason for each part, stating the fact it is based on.
- **FR-008**: All weights, thresholds and label boundaries MUST live in one config file.
- **FR-009**: A part that cannot be measured MUST be left out, the other weights scaled up to fill its place, and
  the reason MUST say it is unknown.
- **FR-010**: Scores MUST be recalculable from stored data alone.
- **FR-011**: Search results MUST include score, label and reasons.
- **FR-012**: Dependency depth MUST come from each package's full resolved dependency tree (its number of levels
  and of packages), obtained from a public dependency service (deps.dev). Only those two numbers are stored. If the
  service has no answer for the current version, the tree of the newest earlier stable version it knows MUST be
  used, and the reason MUST name that version. With no such tree, or with the package's own dependency list
  unknown, depth is unknown.

### Key Entities

- **Vulnerability**: a known issue affecting one package's current version: identifier, severity, affected and
  fixed versions, publication date.
- **Risk score**: a package's number, label and five reasons.
- **Dependency link**: one package directly needing another in the same ecosystem (already stored).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of fully loaded packages are checked for vulnerabilities and have a score with five reasons.
- **SC-002**: For 10 packages checked by hand against the public vulnerability database, all 10 show the same
  vulnerabilities.
- **SC-003**: Checking the 200 stored packages takes under 5 minutes.
- **SC-004**: Running the vulnerability check twice in a row leaves every count unchanged.
- **SC-005**: Recalculating all scores takes under 30 seconds.
- **SC-006**: The developer reviews 20 scores with their reasons and accepts them or records the weights to tune.

## Assumptions

- Only the current version is judged. Older versions are out of scope.
- Stored dependency links hold regular dependencies only, not development or optional ones. Depth uses the tree
  as the dependency service resolves it, which can include some optional, platform-specific packages.
- Maintainers come from the package registries already loaded. GitHub data (last commit, archived) is out of scope.
- The blast radius and graph views are M5 and M6. Running these jobs on a schedule is M7.
- Labels: low 0–33, medium 34–66, high 67–100, adjustable in the config file.
- No package screens yet: results are seen through the commands and search.
