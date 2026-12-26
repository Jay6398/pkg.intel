# Research: npm Packages

Measured against the live sources on 2026-12-26.

## 1. Which ranked list

- **Decision**: `npm-high-impact`, the dependents ranking (`lib/top-dependent.js`, via unpkg.com). One
  request, about 0.1 MB, 4,687 names, MIT licence. The file is read as text and never run.
- **Rationale**: The download ranking's top 100 is mostly low-level helpers (`semver`, `ms`, `ansi-styles`);
  `express` is 264th and `lodash` 258th. By dependents, `react` is 3rd, `lodash` 16th, `axios` 36th and
  `express` 38th, which are the packages people choose between.
- **Alternatives**: The download ranking (rejected above). ecosyste.ms gives download counts but sends about
  13 MB per 100 packages.
- **Consequence**: npm rows in `packages.csv` have no download number.

## 2. Which registry document

- **Decision**: The full package document, `registry.npmjs.org/<name>`.
- **Rationale**: One request gives everything, including the release date of the latest version.
- **Alternatives**: `<name>/latest` is tiny but has no release date. The short install format has no
  description or keywords.
- **Cost**: Documents can be large (`next` 32 MB, `typescript` 16 MB). A sample of 100 totalled 64 MB
  before compression. That is acceptable for 100; look again before loading 1,500.

## 3. Weekly downloads

- **Decision**: One request per package to `api.npmjs.org/downloads/point/last-week/<name>`.
- **Rationale**: 100 requests with the normal 0.5 s pause all succeeded. A failure leaves any earlier value.
- **Alternatives**: The bulk form refuses scoped names, so it needs two code paths. Revisit when loading 1,500.

## 4. Dependencies

- **Decision**: `dependencies` plus peer dependencies that are not optional, minus `optionalDependencies`, as
  in the spike. `npm:other@range` links `other`. Git, web, file and workspace addresses are left out.

## 5. Names

- **Decision**: npm names are stored as published and matched ignoring capitals only. PyPI names keep the
  PyPI rule, where `.`, `-` and `_` are the same.
- A name from the list is checked against npm's allowed characters before it is put in an address.

## 6. Language wording

- **Decision**: These limit the results:
  - "Python / JavaScript / Node / Node.js / JS" followed by "equivalent", "alternative", "version",
    "replacement", "library", "package" or "module"
  - "in <language>" or "for <language>" at the end of the query, or before punctuation or a joining word
- **Rationale**: It matches the clarified rule with a few patterns that are easy to test. "JavaScript parser"
  and "formatter for Python files" do not limit.
- **Known limit**: "parser for JavaScript" is read as asking for npm, although it may mean the input language.
  Accepted 2026-12-26 and recorded in FR-014.
- Two languages in one query means both ecosystems.

## 7. Load results (2026-12-26)

| Check | Result |
|---|---|
| SC-001 npm packages fully stored | 100 of 100 (PyPI: 100 of 100 as well) |
| SC-002 time | Both ecosystems together: 6 min 2 s, then 5 min 12 s |
| SC-003 second run | Unchanged: 735 packages (535 stubs), 936 dependency links, 374 maintainers, 617 maintainer links |
| Gaps | 4 npm packages publish no size (`babel-cli`, `babel-preset-es2015`, `babel-preset-react`, `istanbul`) |

**SC-004**, for `express`, `lodash`, `axios`, `react` and `@babel/core`:

- npmjs.com refuses automated requests, so its pages were not read.
- Versions and release dates match deps.dev for all five.
- Dependencies match deps.dev for `express`, `lodash` and `react`. deps.dev had none yet for `axios` and
  `@babel/core`, so those match npm's version document only.
- Weekly downloads come from npm's only download source and have not been checked independently.

## 8. Search results (2026-12-26)

100 npm packages prepared in 21 seconds. The 100 PyPI packages were not redone.

| Criterion | Target | Measured |
|---|---|---|
| SC-005: npm and cross-ecosystem queries, expected package in the top 5 | 8 of 10 | Pass, 13 of 14 |
| SC-006: queries answered in under 1 second | 95% | Pass, 44 of 44 |

The 30 existing queries, limited to PyPI:

| Search criterion | Before | Now |
|---|---|---|
| Ordinary queries, expected package in the top 5 | 10 of 12 | 10 of 12 |
| Comparisons that leave the named package out | 12 of 12 | 12 of 12 |
| Comparisons with an expected alternative in the top 5 | 8 of 12 (fail) | 8 of 12 (fail, unchanged) |
| No-match queries that say so | 6 of 6 | 6 of 6 |

- **The one npm miss:** "JavaScript alternative to pytest" returns nothing. `sinon` came closest at 0.30, under the
  minimum of 0.37.
- **Weak answer:** "Python equivalent of express" puts `fastapi` fourth, behind three HTTP clients. It counts as a
  pass, but it is not a good answer.
- **One result only:** "date handling" limited to npm returns just `moment`; nothing else reaches the minimum.
