# Research: Vulnerabilities and Risk Score

Live answers were checked on 2026-12-26 with public package names.

## Getting vulnerabilities

**Decision**: `POST /v1/querybatch` with every package and version (up to 1,000 per request, following
`next_page_token`), then `GET /v1/vulns/{id}` once per different ID.

**Rationale**: The batch answer holds only `id` and `modified`. Details are needed for few IDs, so this is far
fewer requests than one per package (200 now, 3,000 later).

**Alternatives**: `POST /v1/query` per package returns full records but costs one request each.

## Duplicate records

**Decision**: Records that share an ID or alias are one vulnerability. Keep the `GHSA-` ID if there is one, the
highest stated severity, and the earliest publication date. Skip records marked `withdrawn`.

**Rationale**: `jinja2` 2.10 returns 12 records that describe 6 issues (each as `GHSA-` and `PYSEC-`).

## Severity

**Decision**: Read `database_specific.severity` (`LOW`, `MODERATE`, `HIGH`, `CRITICAL`; `MODERATE` is stored as
medium). Anything else is `unknown`.

**Rationale**: GitHub records state the word. `PYSEC-` records give only a CVSS code or nothing, and they are
usually merged with a GitHub record.

**Alternatives**: Calculating a number from the CVSS code needs a new library or a long formula.

## Fixed and affected versions

**Decision**: Use the `affected` entries for this ecosystem and name. Affected versions are written from the
ranges, such as `>=0,<2.10.1`. The fixed version is the lowest `fixed` value above the current version, and
empty if there is none or it cannot be compared.

## Dependency trees

**Decision**: `GET https://api.deps.dev/v3/systems/{pypi|npm}/packages/{name}/versions/{version}:dependencies`,
with the name encoded (`@types/node` becomes `%40types%2Fnode`). Packages in the tree = nodes minus the package
itself. Levels = the longest of the shortest paths from it. No answer (404) or a non-empty `error` means unknown.

**Rationale**: One request per package, well under a second. Measured: `requests` 5 nodes, `express` 72,
`next` 51, `numpy` 1. Shortest paths stay correct when packages depend on each other in a loop.

## Releases deps.dev has not read yet

**Decision**: When there is no tree for the current version, ask for the package's version list and try up to 20
earlier stable versions, highest first. A stored tree is only replaced by a newer one.

**Rationale**: On the first run 54 of 200 packages had no tree, all with releases from the last weeks. With the
fallback none did. A tree changes little between releases, and the reason names the version used.

**Cost**: Such a package is asked about again on every run until the current version is answered. A repeat run
took about 2 minutes instead of 39 seconds; a first run 4 minutes 5 seconds.

## When to ask again

**Decision**: Vulnerabilities every run; trees only when the stored tree is not from the current version. Each
stores its version. After a new release the old vulnerability check counts as not checked, while the old tree is
used and named until a newer one is found.

**Rationale**: New vulnerabilities appear for old releases. A published release's tree changes little, and repeat
runs stay quick.

## Storing reasons

**Decision**: The score and its reasons are saved on the package. Reasons use a `JSONB` column (a Postgres column
that holds a list). The label is worked out from the score when shown.

**Rationale**: Search stays a single read, and a changed label boundary needs no rescoring.

**Alternatives**: Scoring during each search repeats work and needs extra reads.

## Sending requests

**Decision**: `fetchers/http.request` gets an optional `json` body and then uses POST, keeping the same pauses
and retries.
