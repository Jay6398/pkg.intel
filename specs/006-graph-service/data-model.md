# Data Model: Dependency Graph and Blast Radius

No tables or columns change. Both answers are read from `package` and `package_dependency`.

## Read

- `package`: id, name, latest_version, is_stub, direct_dependency_count, risk_score, risk_reasons (one ecosystem).
- `package_dependency`: package_id, depends_on_id, where not development-only (same ecosystem).

## Built in memory, per request

**Graph node**

| Field | Meaning |
|---|---|
| name | Stored name |
| version | Latest version, empty for a stub |
| level | Links from the root; the root is 0. Called `distance` in a blast radius |
| dependencies | `known`, `not loaded` or `not published` |
| risk_score, risk_label, risk_reasons | As in search results |

**Dependency graph**: ecosystem, root name, max_levels, truncated, nodes, links (from name, to name).

**Blast radius**: ecosystem, the package's node, total, direct, packages, note.

## Rules

- A node appears once, at its smallest level.
- Links join listed nodes only.
- Nodes are ordered by level, then name; links by from, then to.
- The root is never one of its own dependents.
