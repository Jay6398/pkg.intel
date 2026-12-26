# Data Model: Plain-English Search

## `package` (changed by migration 0002)

| Column | Type | Meaning |
|---|---|---|
| `keywords` | list of text, may be empty | The package's keywords. Empty for stubs and packages with none |
| `embedded_from` | text, may be empty | Model name and text the embedding was made from |
| `embedding` | vector(384), existing | Filled by `prepare_search` |

**A package is searchable** when it is not a stub and has an embedding.

**A package needs preparing** when it is not a stub and `embedded_from` differs from
`<model name>\n<name. summary. keywords>` (missing parts are left out).

## In memory only

**ParsedQuery**

| Field | Meaning |
|---|---|
| `kind` | `name`, `comparison` or `words` |
| `named` | Stored packages the query names |
| `unknown` | Named packages that are not stored (FR-011) |
| `other_words` | The query without the comparison phrase and names. May be empty |

**SearchResult**

| Field | Meaning |
|---|---|
| `name` | Always present |
| `summary` | May be unknown (`null`) |
| `size_mb` | May be unknown (`null`), never replaced by 0 |
| `direct_dependency_count` | May be unknown (`null`). 0 means it really has none |
| `closeness` | 1 minus the cosine distance. Higher is closer, at most 1 |

**TestQuery** (`data/test_queries.json`)

| Field | Meaning |
|---|---|
| `query` | The text to search |
| `group` | `ordinary`, `comparison` or `no_match` |
| `expected` | Package names, any of which counts. Empty for `no_match` |
| `left_out` | Comparisons only: names that must not appear |

At least 10 ordinary, 10 comparison and 5 no-match queries. If there are too few packages with a real
alternative, a comparison may name the same package again in different words.
