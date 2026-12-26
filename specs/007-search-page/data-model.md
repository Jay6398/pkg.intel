# Data Model: Search Page

No tables or columns change.

## Read from the database

| Table | Column | Used for |
|---|---|---|
| `package` | `last_release` | "2w ago" on a card |
| `ingest_run` | `job_name`, `status`, `finished_at` | The header date |

## Changed shape

**SearchResult** gains `last_release`: a date, or nothing when unknown.

## In the page only

**Reply** (what the API client returns)

| Field | Meaning |
|---|---|
| `state` | `ok`, `refused` (the query was not accepted) or `unavailable` |
| `data` | The API's answer when `ok` |
| `message` | A plain sentence otherwise |

**Kept for the visit**: the theme (`dark` or `light`), and the last good answer with the query and ecosystem it
belongs to.

**Kept in the browser**: a cookie `theme` (one year).

**Kept in the address**: `q`, and `ecosystem` when it is `pypi` or `npm`.

## Which state the page shows

| Situation | State |
|---|---|
| No `q`, and Search not pressed | Before the first search |
| Search pressed with an empty box | The API refuses it (`refused`) |
| Waiting for the answer | Searching |
| `ok` with results | Results, plus the answer's message if any |
| `ok` without results | No good match, using the answer's message |
| `refused` | The rule the query broke |
| `unavailable` | Search unavailable, or the service's own sentence |
