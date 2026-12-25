# Data Model: Data Foundation

Follows section 8 of the project document. "Later" means the column exists and stays empty in this feature.

## package

| Column | Type | Rule |
|---|---|---|
| `id` | integer | Primary key |
| `ecosystem` | text | `pypi` or `npm` |
| `name` | text | Normalised. Unique with `ecosystem` |
| `latest_version`, `summary` | text | Empty allowed |
| `size_mb` | number | Empty if not measured. 1 MB is 1,048,576 bytes |
| `direct_dependency_count` | integer | Empty for a stub or if unknown; 0 is a real answer |
| `dependents_count` | integer | Default 0, recounted after a run |
| `last_release` | date | |
| `is_deprecated` | yes/no | Default no |
| `is_active`, `is_pinned` | yes/no | Defaults yes and no |
| `is_stub` | yes/no | Yes until loaded in full |
| `source` | text | `curated` or `on_demand`; empty for a stub |
| `added_at`, `updated_at` | time | |
| `embedding` | vector(384) | Later |
| `weekly_downloads`, `risk_score` | number | Later |

**States**: stub (name only) → full. A full package never becomes a stub again.

## package_dependency

`id`, `package_id` (the dependent), `depends_on_id`, `version_range` (may be empty), `is_dev_only` (always no
here). Unique on (`package_id`, `depends_on_id`). Both columns are deleted with their package.

## maintainer and package_maintainer

`maintainer`: `id`, `username`, `source` (`pypi`), `is_organisation`. Unique on the last three.
An owning organisation is always saved, with `is_organisation` set, in addition to any people.
`package_maintainer`: `package_id`, `maintainer_id`, together the primary key. Deleted with the package.

## package_usage

`package_id` (primary key, deleted with the package), `view_count`, `search_hit_count` (both 0),
`last_accessed_at` (empty), `first_added_at`. Created for listed packages only.

## ingest_run

`id`, `job_name`, `started_at`, `finished_at`, `packages_updated`, `new_vulnerabilities` (0), `status`:
`running` → `success`, `partial` (some packages failed) or `failed` (none loaded, or the run was stopped).

## Tables created for later features

- `vulnerability`: `id`, `package_id`, `osv_id`, `severity`, `affected_versions`, `fixed_version`,
  `published`. Unique on (`package_id`, `osv_id`).
- `fetch_job`: `id`, `ecosystem`, `name`, `package_id` (emptied if the package is deleted), `status`,
  `error_message`, `requested_by`, `requested_at`, `finished_at`.
- `cleanup_run`: `id`, `started_at`, `finished_at`, `dry_run`, `packages_deleted`, `db_size_before_mb`,
  `db_size_after_mb`, `status`.

## The package list file

`data/packages.csv`, header `ecosystem,name,downloads`, most downloaded first, 1,500 rows.
