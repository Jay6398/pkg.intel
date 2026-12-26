# Feature Specification: Dependency Graph and Blast Radius

**Feature Branch**: `007-graph-service`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "M5: graph service for dependency depth and blast radius. For a stored package (PyPI or npm), return its dependency graph limited to about 3 levels, and its blast radius: the stored packages that depend on it directly or indirectly. Computed from the stored direct edges with networkx, no live external calls. Exposed through the FastAPI backend for the later Streamlit UI (M6)."

## Clarifications

### Session 2026-12-26

- Q: Most npm links end at name-only packages. Load them so graphs go deeper? → A: No. Show them as end points
  marked "not loaded"; graphs deepen as more packages are loaded (M7).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See what a package pulls in (Priority: P1)

The developer asks for a stored package by ecosystem and name and gets its dependency graph: the packages it needs,
what those need, and so on up to a level limit, with the links between them.

**Why this priority**: The graph is the main thing the package page (M6) will draw.

**Independent Test**: Store a small made-up set of packages with known links, ask for the graph of the top one, and
compare the packages, levels and links with the set.

**Acceptance Scenarios**:

1. **Given** a loaded package with dependencies of its own dependencies, **When** its graph is requested, **Then**
   the answer lists each package once, with its level, and each direct link between the listed packages.
2. **Given** dependencies deeper than 3 levels, **When** the graph is requested, **Then** only 3 levels are listed
   and the answer says more exist.
3. **Given** a dependency that is stored by name only, **When** it appears in a graph, **Then** it is marked as not
   loaded, so its own dependencies are unknown rather than none.
4. **Given** a name that is not stored, **When** its graph is requested, **Then** the answer says it is not tracked.

---

### User Story 2 - See who is affected by a package (Priority: P1)

The developer asks which stored packages depend on a package, directly or indirectly, to judge how far a problem in
it would spread.

**Why this priority**: Blast radius is one of the two facts this milestone exists for.

**Independent Test**: In the same made-up set, ask for the blast radius of the bottom package and check every
package above it is listed once with its distance.

**Acceptance Scenarios**:

1. **Given** packages that depend on the chosen one through a chain, **When** its blast radius is requested,
   **Then** each is listed once with its shortest distance, with a total and a count of direct dependents.
2. **Given** a package nothing depends on, **When** its blast radius is requested, **Then** the total is zero.
3. **Given** a package stored by name only, **When** its blast radius is requested, **Then** it is answered like
   any other.
4. **Given** any answer, **When** it is shown, **Then** it says the count covers only the packages in this dataset.

### Edge Cases

- Packages that depend on each other in a loop: each is listed once and the request ends.
- The same package reached by several routes: listed once, at its shortest distance, with all its links kept.
- The same name in both ecosystems: the two never mix.
- Names with a slash or `@` (scoped npm names such as `@types/node`) work.
- Names written differently from the stored form (PyPI treats `Typing_Extensions` as `typing-extensions`) are found.
- A package whose dependency list is not published: the answer says its dependencies are unknown, not none.
- A package with no dependencies: a graph of that package alone.
- A very large graph (hundreds of packages) is still answered in full within the level limit.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST return the dependency graph of any stored package, identified by ecosystem and name.
- **FR-002**: The graph MUST be limited to 3 levels (direct dependencies are level 1), and MUST say whether stored
  dependencies exist beyond the limit. The limit MUST be changeable in one place.
- **FR-003**: Each package in an answer MUST carry its name, latest version, level or distance, risk score, label
  (or "not scored") and reasons, and whether its dependencies are known, not loaded or not published.
- **FR-004**: The system MUST return every stored package that depends on the chosen package, directly or
  indirectly, with no level limit, each with its shortest distance.
- **FR-005**: The blast radius MUST be reported separately from the risk score and MUST NOT change it.
- **FR-006**: Both answers MUST come only from stored data, with no call to outside services, and MUST NOT change
  what is stored.
- **FR-007**: Unknown MUST be told apart from none: packages whose dependencies are not known are marked.
- **FR-008**: A name that is not stored, or an ecosystem that does not exist, MUST get a clear answer saying so.
- **FR-009**: A name-only package in a graph MUST be shown as an end point marked "not loaded". Nothing is fetched
  to expand it.

### Key Entities

- **Dependency graph**: a root package, the packages within the level limit, their levels and the links between them.
- **Blast radius**: a package, the stored packages that depend on it with their distances, and the totals.
- **Dependency link**: one package directly needing another in the same ecosystem (already stored).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For 5 packages from each ecosystem checked by hand against the stored links, graph and blast radius
  match exactly.
- **SC-002**: Every one of the stored packages can be asked for both answers without an error.
- **SC-003**: 95% of requests are answered in under 1 second.
- **SC-004**: Asking for any number of graphs leaves the stored data unchanged.

## Assumptions

- Stored links hold what a normal install brings in: regular dependencies and, for npm, required peer dependencies
  (ones the installing project must provide). Development and optional ones are not shown.
- A graph shows the latest version of each package. It does not resolve which versions would be installed together.
- The stored depth and tree size used by the risk score (from deps.dev) are unchanged. They describe the full tree,
  so they can differ from what the graph shows.
- Drawing the graph is M6. Counting page views is M9.
