# Research: Plain-English Search

## 1. Collecting keywords

- **Decision**: The PyPI fetcher reads `info.keywords`, a single string, split by commas if it has any, else by
  spaces. Running `ingest` again fills the column for packages already stored.
- **Rationale**: `ingest` already re-reads and updates every package, so no extra command is needed.
- **Alternatives**: A separate backfill command (more code for a one-time need).
- **Note**: Many packages have no keywords (14 of 40 in the spike). Their text is name and summary.

## 2. Knowing what a package was prepared from

- **Decision**: Store `embedded_from`: the model name, a line break, then the exact text that was embedded.
  A package is prepared when this differs from what would be built now.
- **Rationale**: One comparison covers new, changed and new-model cases, and it can be read with plain SQL.
- **Alternatives**: A hash of the text (smaller, but unreadable); comparing `updated_at` (every load changes it).

## 3. Loading the model

- **Decision**: Try the local copy first, and download only if there is none. The API loads it once at start-up.
  `HF_HOME` in `.env` still chooses where it is kept.
- **Rationale**: Loading takes seconds, so doing it per query would break the 1-second goal. The local-first
  step means a search needs no internet after the first run.
- **If it fails**: The API still starts, and a search answers that the model could not be loaded.

## 4. Finding the closest packages

- **Decision**: pgvector cosine distance with `ORDER BY ... LIMIT`, no index. Closeness is `1 - distance`.
- **Rationale**: The spike measured under 5 ms for 40 rows; a few thousand rows are still fast without an index.
- **Alternatives**: An HNSW index (approximate, and not needed yet); comparing in Python with numpy.

## 5. Recognising comparisons and names

- **Decision**: A few fixed phrases: "alternative(s) to", "equivalent of/to", "instead of", "replacement for",
  "similar to", "like", plus "`<stored name>` alternative/replacement/equivalent". Names follow the phrase,
  joined by "and", "or", "vs" or commas, and are compared the same way PyPI compares names
  (`canonicalize_name`).
- A name counts only if the package is fully stored. A stub has no description, so it is "not known".
- An unknown name is reported only when it clearly is one: it ends the query, or is followed by a joining word
  such as "with", "for" or "but". This avoids reporting "writing" in "instead of writing SQL".
- "like" counts only before a stored name, and not in "would like".
- **Alternatives**: A language model to read the query (not free or much heavier); leaving out every named
  package (rejected in the spec).

## 6. What to compare against

| Query | Compared against |
|---|---|
| Only a stored package name | That package's stored embedding. It is listed first and skips the minimum |
| Comparison with stored names | A new embedding of the other words plus each named package's summary and keywords, or its name if it has neither |
| Anything else | A new embedding of the query |

- **Rationale**: Leaving the name out of the comparison text stops look-alike names from scoring high. The name
  is used only when there is nothing else, so empty text is never embedded.

## 7. Minimum closeness

- **Decision**: One setting, `MIN_CLOSENESS`, in `config.py`. It starts at 0.30 and is then set from the scores
  that `check_search` prints for the test queries.
- **Rationale**: The right value depends on the model and the data, so it has to be measured.
- **Two kinds of score**: Typed queries and package-to-package matches may score differently. `check_search`
  prints the two ranges apart. Split the setting in two only if one value cannot serve both.
- **Limit**: The value is tuned on the same queries it is judged by, so SC-004 is somewhat optimistic.

## 8. Testing without the model

- **Decision**: Tests pass in a fake model that returns small, chosen vectors (padded to 384).
- **Rationale**: Tests stay fast, need no download, and expected order is exact.
- `check_search` is the one place that judges the real model.

## 9. Error answers

- **Decision**: Each known failure maps to a fixed sentence (see the contract). The real error is never sent.
- **Rationale**: FR-013; a fixed sentence cannot leak a password or address.
