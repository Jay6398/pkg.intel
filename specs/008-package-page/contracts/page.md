# Contract: the page

## Address

`/?package=<ecosystem>/<name>`, optionally with `q` and `ecosystem` from the search it came from. Without
`package` it is the search view. Every link from one package to another keeps `q` and `ecosystem`, so
"Back to results" always returns to the same search.

## From top to bottom

1. Logo; data date; "Back to results"; theme toggle.
2. Name and ecosystem tag, summary and version; install command with Copy.
3. Four tiles: risk ring with its sentence, install size, direct dependencies, last release.
4. Dependency graph card (tabs "Depends on" and "Depended on by"; levels 1, 2, 3 for the first; drawing; "All
   packages" list), beside "Why this score" with a bar per part.
5. Known vulnerabilities beside Maintainers.
6. "Similar, but different".

On narrow screens everything stacks; tiles are two across.

## Messages

| Case | Text |
|---|---|
| Not tracked | "This package is not tracked." |
| Stub (shows only the heading, this message and "Depended on by") | "This package is known by name only. Its details are not loaded." |
| Not checked | "Not checked for this version yet." |
| None open | "No known vulnerabilities." |
| No maintainers | "No maintainers published." |
| No similar | "No similar package found." |
| Dependencies unknown | "Its dependencies are not known." |
| Some listed are name-only | "N of these are not loaded, so their own dependencies are not shown." |
| More than drawn | "Showing 40 of N. All are in the list below." |
| Deeper than the chosen level, or than 3 | "There are more levels below." |
| Blast radius | "N stored packages depend on this, M directly. Counts only the packages stored in this app." |
| Loading | "Loading..." |
| Unavailable | The API's sentence, or "The service is unavailable. Check that the API is running, then try again." |

## Install command

`pip install <name>` for PyPI, `npm install <name>` for npm.
