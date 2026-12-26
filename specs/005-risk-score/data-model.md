# Data Model

## New columns on `package` (migration 0003)

All may be empty.

| Column | Type | Meaning |
|---|---|---|
| `vulns_version` | string | Version whose vulnerabilities were last checked |
| `tree_version` | string | Version the stored tree is from; may be earlier than the current one |
| `tree_package_count` | int | Packages in the tree, without the package itself |
| `tree_depth` | int | Levels; direct dependencies are level 1 |
| `risk_reasons` | JSONB | List of `{"part", "points", "text"}`, one per part |

`risk_score` already exists.

**Rules**

- Vulnerabilities count as checked only if `vulns_version` equals `latest_version`.
- The tree counts as known if there is one and `direct_dependency_count` is not empty. If `tree_version` differs
  from `latest_version`, the reason names it.
- Stubs have no score and no reasons.

## `vulnerability` (exists, now filled)

One row per package and merged issue. `severity` is `low`, `medium`, `high`, `critical` or `unknown`.
`affected_versions`, `fixed_version` and `published` may be empty. Each refresh replaces the rows of a package
whose lookup succeeded, and leaves the others alone. A row is "new" if its `osv_id` was not stored for that
package before.

## `ingest_run` (exists)

`refresh_risk` records `job_name = "refresh_risk"`, `packages_updated` = packages checked and
`new_vulnerabilities`. Status is `partial` if some lookups failed and `failed` if none worked.

## Facts given to the scorer

| Fact | Unknown when |
|---|---|
| Open vulnerability severities | Not checked for this version |
| Number of maintainers, organisation-owned | No maintainers and no organisation |
| Last release date | Not published |
| Tree package count and levels | No tree stored, or the dependency list is unknown |
| Deprecated | Never |
