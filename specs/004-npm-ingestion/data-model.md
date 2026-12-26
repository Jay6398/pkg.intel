# Data Model: npm Packages

No tables or columns change. The model is in section 8 of the project document.

| Field | For npm |
|---|---|
| `package.ecosystem` | `npm`; unique together with `name` |
| `package.name` | As published, including any scope (`@babel/core`) |
| `package.latest_version` | The version tagged `latest` |
| `package.summary`, `keywords` | From that version; may be empty |
| `package.size_mb` | The published unpacked size; empty if not published |
| `package.weekly_downloads` | Last week's downloads; empty for PyPI. A failed request keeps the old value |
| `package.last_release` | The date the latest version was published |
| `package.is_deprecated` | The latest version carries a deprecation message |
| `package_dependency` | Between two npm packages; `version_range` as written |
| `maintainer.source` | `npm`; never an organisation |

## PackageData

The one object both fetchers return. It gains `ecosystem` ("pypi" or "npm") and `weekly_downloads` (may be
empty).

## Search

- A named package is identified by ecosystem and name, so `requests` can be two packages.
- A search result gains `ecosystem`.
