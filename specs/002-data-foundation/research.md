# Research: Data Foundation

**Checked** means confirmed on this computer or against the live source on 2026-12-25.

## 1. Ranked list

**Decision**: `https://hugovk.dev/top-pypi-packages/top-pypi-packages.min.json`. Take the first 1,500 rows.

**Rationale**: **Checked.** It has 15,000 rows of `project` and `download_count`, is 0.75 MB, needs no key, was
last updated 2026-12-01, and has no duplicate or unnormalised names. All of the top 100 publish a wheel, so
their size can be measured.

**Alternatives**: PyPI download statistics through BigQuery (needs an account).

## 2. Migrations

**Decision**: Alembic 1.20.1, with one hand-written first migration. It enables `vector`, then creates the
tables. A `setup_database` command runs it and turns errors into plain messages.

**Rationale**: **Checked.** The version is over two weeks old and needs only SQLAlchemy and Mako. The local
user is a superuser, which enabling `vector` requires. Supabase also allows it.

**Alternatives**: `create_all()` (no history, against constitution IV); running `alembic upgrade head`
directly (a stopped database prints a long traceback).

## 3. Test database

**Decision**: A second database, `package_intel_test`, with its address in `TEST_DATABASE_URL`. Tests refuse
any database whose name does not end in `_test`. The test address is passed to Alembic by the caller, so tests
can never migrate the development database. Tests that use the database fixture start with empty tables. If it is missing, those tests fail with instructions.

**Rationale**: A name rule is harder to get wrong than comparing two addresses. Failing is better than
skipping, because a skipped test looks like a pass.

## 4. Package names

**Decision**: Store `packaging.utils.canonicalize_name(name)`, so `Typing_Extensions` and `typing-extensions`
are one package.

## 5. Reading a package

**Decision**: As proven in the spike (`specs/001-spike/research.md` sections 1 to 4): `/pypi/<name>/json`,
project status from `/simple/<name>/`, size from the end of the Linux wheel (requested by start position),
dependencies judged for Python 3.12 on 64-bit Linux. The code is rewritten in `src/fetchers/`.

**Changes from the spike**: a size that cannot be downloaded is a warning, not a failed package. Each
dependency also keeps its version range. A `Retry-After` header is respected, up to 60 seconds.

## 6. Repeat runs

**Decision**: Read the stored version and size first. If the version is the same and a size is stored, do not
measure again (FR-023). Everything else is updated.

## 7. Saving

**Decision**: One transaction per package. "Insert or update" on ecosystem and name; stubs are inserted with
"do nothing if present"; a package's dependency and maintainer links are replaced. Dependents are recounted
once, after the last package.

**Rationale**: A transaction means all or nothing (FR-013), so a stopped run leaves no half package.

## 8. Speed

100 packages need about 300 requests with a 0.5 second pause. **Checked** on 2026-12-25: opening a new
connection for every request took 56 seconds for 10 packages, close to the 10 minute target for 100. One
shared connection per run is therefore used.
