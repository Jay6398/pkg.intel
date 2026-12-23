# Data Model: Feasibility Spike

## Sample package

Saved in `spike/data/packages.json`, one entry per package.

| Field | Type | Essential | Notes |
|---|---|---|---|
| `ecosystem` | `pypi` or `npm` | Yes | Unique together with `name` |
| `name` | text | Yes | |
| `version` | text | Yes | Latest version |
| `summary` | text | Yes | Empty counts as missing |
| `dependencies` | list of names | Yes | An empty list is valid |
| `last_release` | date | Yes | |
| `keywords` | list of text | No | Empty counts as missing, warning only |
| `unpacked_size_mb` | number | No | 1 MB is 1,048,576 bytes |
| `maintainers` | list of names | No | |
| `deprecated` | yes or no | No | |
| `vulnerability_ids` | list of text | No | An empty list is valid |

A value that could not be found is saved as `null`, so "missing" and "none" stay different.

If a package cannot be collected at all, it is saved in a separate `failures` list with its ecosystem,
name, source and reason.

## Fixed package list

| Ecosystem | Packages |
|---|---|
| PyPI (20) | pandas, polars, duckdb, numpy, requests, httpx, aiohttp, flask, django, fastapi, python-dateutil, arrow, pendulum, sqlalchemy, pytest, pydantic, click, rich, beautifulsoup4, pillow |
| npm (20) | express, koa, fastify, axios, got, node-fetch, moment, dayjs, date-fns, luxon, lodash, react, vue, typescript, jest, eslint, chalk, commander, uuid, request |

`request` is included on purpose because npm marks it as deprecated.

## Test queries and expected answers

A query succeeds if **any** expected package is in the top five.

| Query | Expected packages |
|---|---|
| lightweight alternative to pandas | polars, duckdb |
| Python equivalent of express | flask, fastapi |
| HTTP client library | requests, httpx, aiohttp, axios, got, node-fetch |
| date and time handling | python-dateutil, arrow, pendulum, moment, dayjs, date-fns, luxon |
| web framework | flask, django, fastapi, express, koa, fastify |

## Check result

| Field | Type | Notes |
|---|---|---|
| `name` | text | Package data, Search quality, Database or Memory |
| `passed` | yes or no | |
| `measurements` | names and values | For example `peak memory: 612 MB` |
| `warnings` | list of text | Do not change the result |
| `problem` | text or empty | Plain-English reason for a failure |
| `fallback` | text or empty | Next step, filled in only for a failure |

## Database table

Schema `spike`, table `sample_package`:

| Column | Type | Rule |
|---|---|---|
| `id` | integer | Primary key |
| `ecosystem` | text | Required |
| `name` | text | Required, unique together with `ecosystem` |
| `summary` | text | |
| `embedding` | `vector(384)` | Required |

## Pass rules

| Check | Passes when |
|---|---|
| Package data | No failures, no rate-limit answers, and no essential field missing in any of the 40 |
| Search quality | At least 4 of 5 queries succeed |
| Database | 40 rows are stored, and one search returns 5 ranked rows in under 1 second |
| Memory | Peak is under 1,024 MB. A peak of 900 MB or more passes with a warning |
| Overall | All four pass |

## Fallbacks shown on failure

| Check | Fallback (based on section 15 of the project document, with the database one adapted for local Postgres) |
|---|---|
| Package data | Use deps.dev for the missing fields, or drop the field from v1 |
| Search quality | Add the first README paragraph to the text, or try another model |
| Database | Check that local Postgres is running, or try Neon or Supabase |
| Memory | Use a smaller model, a separate worker, or a host with more memory |
