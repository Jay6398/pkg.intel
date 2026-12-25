# Research: Feasibility Spike

Findings marked **Checked** were confirmed against the live services on 2026-12-23. Sections 1 to 3 were
checked again for all 40 packages on 2026-12-25 and corrected.

## 1. Where each field comes from

**Decision**

| Field | PyPI (`/pypi/<name>/json`) | npm (`registry.npmjs.org/<name>`) |
|---|---|---|
| Version | `info.version` | `dist-tags.latest` |
| Summary | `info.summary` | `description` of the latest version |
| Keywords | `info.keywords` (often empty) | `keywords` |
| Unpacked size | Added up from the package file, see 2 | `dist.unpackedSize` |
| Dependencies | `info.requires_dist`, filtered, see 3 | `dependencies`, filtered, see 3 |
| Maintainers | `ownership.roles`, plus `ownership.organization` | `maintainers` |
| Last release | Upload time of the latest version's files | `time[<version>]` |
| Deprecated | Project status `deprecated` or `archived`, classifier `Development Status :: 7 - Inactive`, or yanked | `deprecated` message |
| Vulnerabilities | OSV batch query, then severity by ID | OSV batch query, then severity by ID |

**Rationale**: **Checked.** One request per package gives almost everything. pandas and fastapi both
had empty `keywords`, `author` and `maintainer` on PyPI, but `ownership` listed the owners. OSV
returned vulnerabilities for old `requests` and `express` versions, and an empty result for a clean
package.

**Alternatives considered**: deps.dev (kept as the fallback for missing fields), GitHub (needs a token,
out of scope).

**Organizations**: **Checked.** `flask`, `django` and `click` list an organization but no people. Later, the
risk score must not treat that as "no maintainers".

**Severity**: **Checked.** The batch query (`/v1/querybatch`) returns only IDs and dates. One request per ID
to `/v1/vulns/<id>` returns `severity` (a CVSS code) and often a word such as `MODERATE` in
`database_specific.severity`. Save the word if there is one, otherwise the CVSS code. If the batch answer
has a `next_page_token`, ask for the next page. Only 2 of the 40 packages had a vulnerability, so
`requests` 2.19.0 is looked up too.

**PyPI project status**: **Checked.** It is not in `/pypi/<name>/json`. It needs one small extra request to
`/simple/<name>/` with the header `Accept: application/vnd.pypi.simple.v1+json`, under `project-status`.

**Limit to record**: PyPI maintainers must set the project status themselves, so an abandoned package can
still say `active` (`nose` does). This field is less reliable on PyPI than on npm.

## 2. Unpacked size for PyPI

**Decision**: Choose one wheel per package, download only its last 1 MB into memory, read the ZIP file list
stored there with Python's `zipfile`, and add up the unpacked sizes. Prefer a wheel for Python 3.12 on
64-bit Linux, then a universal wheel, which is the order `pip` uses. The files are never extracted or run.
If there is no wheel, or the list does not fit in the last 1 MB, report the size as missing.

**Rationale**: **Checked.** PyPI only publishes the compressed size, while npm publishes
`unpackedSize`. A wheel is a ZIP file, and the list at its end already contains unpacked sizes. Reading the
end worked for all 20 PyPI packages. The order matters: `aiohttp` is 6.8 MB for Linux but 1.0 MB as a
universal wheel, and `sqlalchemy` is 17.4 MB against 8.3 MB.

**Range requests**: **Checked** on 2026-12-25. PyPI answers HTTP 416 when asked for "the last 1 MB" of a
file smaller than that, so the start position is worked out from the file size.

**Alternatives considered**: compressed size (not comparable with npm), installing each package (slow,
and runs unknown code).

**To watch**: whole wheels would be about 70 MB for these 20 packages. The results should still record how
much was downloaded, because feature 2 needs to know.

**Limit to record**: size without dependencies can mislead. `polars` measures 4.7 MB because its main code is
in a separate dependency, while `pandas` measures 41.5 MB. Feature 2 must decide how "lighter" handles this.

## 3. Counting direct dependencies

**Decision**

- **PyPI**: leave out lines that need an `extra`. Keep a line with a condition only if it applies to
  Python 3.12 on 64-bit Linux. Count each name once. If `requires_dist` is `null` and the release has a
  wheel, there are no dependencies. Without a wheel, the value is unknown and counts as missing.
- **npm**: count `dependencies` and required `peerDependencies`. Leave out `optionalDependencies`,
  `devDependencies` and optional peers.

**Rationale**: **Checked** for PyPI: pandas lists `numpy` twice for different Python versions, `tzdata`
only for Windows, and many test extras. `numpy` and `click` return `null`. A fixed reference system gives the same answer on every
computer. Current npm versions install required peers automatically, so the spec's definition of "a
normal install" includes them.

**Alternatives considered**: using the developer's own computer as the reference (results would change
between machines).

## 4. Being polite to the sources

**Decision**: Wait 0.5 seconds between requests, use a 30-second timeout, try up to 3 times with longer
waits, and send a generic `User-Agent` of `package-intelligence-spike`. Record every "too many requests"
answer (HTTP 429). Any such answer fails the check, even if a retry works, as FR-004 requires.

## 5. Certificates and Avast

**Decision**: Call `truststore.inject_into_ssl()` once at the start of every command.

**Rationale**: **Checked.** Avast re-signs web traffic with its own certificate. Windows trusts it, but
Python's own list does not. `truststore` makes Python use the Windows list, and covers both `requests`
and the model download. Certificate checks stay on.

**Alternatives considered**: turning verification off (unsafe, rejected), turning off Avast's web
scanning (weakens the computer, not needed).

## 6. Keeping large files off C:

**Decision**: `.venv` is already on D:. Set `HF_HOME` in `.env` so the model is stored in
`D:/pkg-intel/hf-cache`, and set `PIP_CACHE_DIR` to `D:/pkg-intel/pip-cache` when installing.

**Rationale**: C: has under 6 GB free and D: has 41 GB. **Checked**: the largest library, PyTorch, is a
126 MB download for Windows and uses only the processor.

## 7. Embeddings and search quality

**Decision**: Use `all-MiniLM-L6-v2` (384 numbers per text). The text for each package is its name,
summary and keywords. Compare by cosine similarity. The expected answers are fixed in
[data-model.md](./data-model.md) before the first run.

**Rationale**: This is the model and text chosen in sections 5 and 16 of the project document.

**Fairness rule**: if the check fails, the expected answers are not edited to make it pass. The
fallback is to add more text or try another model.

## 8. Database

**Decision**: SQLAlchemy with the `psycopg` driver. Change the start of the address from
`postgresql://` to `postgresql+psycopg://` in code, so `.env` keeps the standard form. Use a schema
called `spike` with one table, and "insert or update" on ecosystem plus name. Time only the search
itself, not turning the query into an embedding.

**Rationale**: A schema is a named folder inside a database, so it separates test data cleanly.
Insert-or-update makes repeat runs safe.

**Cleanup**: drop the known table, then drop the schema only if it is empty. This cannot remove anything
that the spike did not create.

## 9. Measuring memory

**Decision**: Start a separate Python process that loads the model and embeds one text, then reports
its own peak memory with `psutil` (`peak_wset` on Windows).

**Rationale**: The other checks load the model too, so measuring in the same process would mix the
numbers.

**Limit to record**: a Linux host may use a different amount, so a peak of 900 MB or more
passes with a warning.

## 10. Library versions

**Decision**: Pin exact versions in `src/spike/requirements.txt`, choosing releases that are at least two
weeks old.

**Rationale**: Exact versions make the spike repeatable. **Checked**: the newest PyTorch and `psycopg`
releases are less than a week old, so slightly older ones are safer.
