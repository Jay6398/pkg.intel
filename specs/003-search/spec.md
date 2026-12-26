# Feature Specification: Plain-English Search

**Feature Branch**: `004-search`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Let a developer search the stored PyPI packages in plain English. Each stored
full package gets an embedding made from its name, summary and keywords, and only new or changed ones are
embedded again. A query returns the closest matches with summary, size and dependency count. A query naming a
package, such as "lightweight alternative to pandas", must not return that package as an answer. Show clearly
when nothing matches well. Provide it as a search endpoint. Put all code under src/. npm, risk scores and
screens are out of scope."

## Clarifications

### Session 2026-12-26

- Q: Should words such as "lightweight" change which results come first? → A: No. Results are ordered by closeness in meaning only, and each shows its size and dependency count.
- Q: What comes back when the query is only a package name? → A: That package first, then other close matches.
- Q: In "alternative to requests with async support", do the extra words affect the matches? → A: Yes. Search uses both the description of the named package and the extra words.

## User Scenarios & Testing *(mandatory)*

The user is a developer looking for a library, or the project's developer preparing and checking the search.

### User Story 1 - Prepare stored packages for search (Priority: P1)

The project's developer runs one command that makes every fully stored package searchable.

**Why this priority**: Nothing can be found until packages are prepared.

**Independent Test**: Run the command on the loaded packages, then run it again.

**Acceptance Scenarios**:

1. **Given** fully stored packages that are not yet searchable, **When** the command runs, **Then** each one
   becomes searchable and the output says how many were prepared.
2. **Given** nothing has changed, **When** the command runs again, **Then** no package is prepared again.
3. **Given** a package's summary or keywords changed, **When** the command runs, **Then** only that package is
   prepared again.
4. **Given** a stub, **When** the command runs, **Then** it is skipped.

---

### User Story 2 - Search in plain English (Priority: P2)

A developer describes what they need and gets the closest packages back through the search endpoint.

**Why this priority**: This is the main idea of the product.

**Independent Test**: With prepared packages, send "HTTP client library" and read the results.

**Acceptance Scenarios**:

1. **Given** prepared packages, **When** a query is sent, **Then** the closest matches come back, best first,
   each with name, summary, size, number of direct dependencies and how close the match is.
2. **Given** a result has no summary or size, **When** it is returned, **Then** that value is shown as unknown,
   not as zero.
3. **Given** an empty or far too long query, **When** it is sent, **Then** it is refused with a plain reason.
4. **Given** the database is stopped or no package is prepared, **When** a query is sent, **Then** the answer
   says what is wrong without revealing the password or internal details.

---

### User Story 3 - Ask for an alternative to a package (Priority: P3)

A developer names a library they know and asks for something else like it.

**Why this priority**: The spike showed that the named package comes first, which makes the answer useless.

**Independent Test**: Ask for an alternative to a stored package and check that it is not in the results.

**Acceptance Scenarios**:

1. **Given** `requests` is stored, **When** the query is "alternative to requests", **Then** `requests` is not
   in the results, and the results are chosen using what is known about `requests` and any other words in the query.
2. **Given** a comparison names a package that is not stored, **Then** the search uses the words of the query,
   and says that the named package is not known when it is clearly a name (FR-011).
3. **Given** a query that is not a comparison, such as "library for HTTP requests", **Then** no package is left
   out, even if a word of the query is also a package name.
4. **Given** a package was left out, **Then** the answer says which one and why.

---

### User Story 4 - Know when nothing matches (Priority: P4)

A developer asks for something the stored packages do not offer.

**Why this priority**: Showing unrelated packages as answers destroys trust.

**Independent Test**: Ask for something no stored package does.

**Acceptance Scenarios**:

1. **Given** no package is close enough, **When** the query is sent, **Then** the answer says there is no good
   match and returns no results.
2. **Given** only some packages are close enough, **Then** only those are returned.

### Edge Cases

- A package name is written with different capitals or with `-`, `_` or `.`: it is the same package.
- A query compares two or more packages: leave all of them out.
- A query is only a package name: if it is stored, return it first, followed by other close matches.
- A package has no summary and no keywords: prepare it from its name alone.
- A package's stored details are replaced by a later load: the next preparation picks up the change.
- The search model cannot be loaded: say so plainly.
- A query in another language or made of symbols: answer normally, usually with no good match.

## Requirements *(mandatory)*

### Functional Requirements

**Preparing**

- **FR-001**: The system MUST store each package's keywords, and MUST collect them for packages that are
  already stored.
- **FR-002**: One command MUST prepare every full package from its name, summary and keywords. Stubs are skipped.
- **FR-003**: A package MUST be prepared again only if it is new, or its name, summary or keywords changed, or
  the search model changed.
- **FR-004**: The command MUST show progress and end with how many were prepared, skipped and failed. A failure
  MUST NOT stop the others.

**Searching**

- **FR-005**: A search endpoint MUST accept a plain-English query and an optional number of results, 10 by
  default and at most 50.
- **FR-006**: A query MUST be between 1 and 200 characters after trimming spaces.
- **FR-007**: Results MUST be ordered best first, and each MUST give the name, summary, size, number of direct
  dependencies and how close the match is. The order MUST depend only on closeness in meaning: words such as "lightweight" or "small" MUST NOT make the
  results sort by size or dependency count.
- **FR-007a**: When the query is only the name of a stored package, that package MUST be first, followed by other
  close matches.
- **FR-008**: Searching MUST read only the database and MUST NOT contact any package source.
- **FR-009**: When a query asks for an alternative or equivalent to a named package (for example "alternative
  to", "equivalent of", "instead of", "replacement for", "similar to", "like"), that package MUST NOT be in the
  results.
- **FR-010**: For such a query, the system MUST use both the named package's stored description and the other
  words of the query to find matches, if the package is stored.
- **FR-011**: The answer MUST say which packages were left out. It MUST say that a named package is not known
  when the name ends the query or is followed by a joining word such as "with", "for" or "but". Otherwise the
  words are searched as they are, without a note. After "like", only stored names count as packages.
- **FR-012**: Packages below a minimum closeness MUST NOT be returned. If none reach it, the answer MUST say
  that nothing matches well. The minimum MUST be kept in the settings file.

**Safety and quality**

- **FR-013**: Error answers MUST be in plain English and MUST NOT contain the password, database address or
  internal error details.
- **FR-014**: A list of test queries with expected answers MUST be written from the loaded packages before the
  search is first tried, including comparison queries and queries with no good answer.
- **FR-015**: Automated tests MUST cover preparing and searching without contacting any package source.

### Key Entities

- **Package**: gains its keywords, and a record of what it was prepared from.
- **Search query**: the text, and any package it asks to be compared with.
- **Search result**: a package with summary, size, dependency count and closeness.
- **Test query**: a query with its expected packages, or the expectation of no match.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For at least 8 of 10 ordinary test queries, an expected package is in the first five results.
- **SC-002**: For every comparison test query, the named package is absent.
- **SC-003**: For at least 8 of 10 comparison queries, an expected alternative is in the first five results.
- **SC-004**: For at least 4 of 5 queries with no good answer, the answer says so.
- **SC-005**: Once the search has started, 95% of queries are answered in under 1 second.
- **SC-006**: Preparing 100 packages takes under 5 minutes, and a second run prepares none.

## Assumptions

- The search model tested in the spike (`all-MiniLM-L6-v2`) is used.
- A package is left out only when the query asks for a comparison. Leaving out every named package would hide
  good answers, because names such as `requests` and `packaging` are also ordinary words.
- About 100 PyPI packages are stored, so test queries are about what those packages do.
- The endpoint is for local use in this feature. It has no user accounts, and limits on use come with
  deployment.
- Searches and views are not counted yet.

**Out of scope**: npm, risk scores, screens, filters, the package page, usage counting and deployment.
