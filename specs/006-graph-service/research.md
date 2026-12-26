# Research: Dependency Graph and Blast Radius

## Where the walking happens

- **Decision**: Read one ecosystem's packages and links, build a networkx `DiGraph` for each request.
- **Rationale**: The constitution names networkx. About 900 links now; links never cross ecosystems.
- **Alternatives**: A recursive SQL query (harder to read for a beginner); a graph kept in memory (goes stale when
  packages are loaded).

## networkx version

- **Decision**: Pin 3.6.1.
- **Rationale**: 3.7 requires Python 3.12; the project supports 3.11.

## Addresses

- **Decision**: `/graph/{ecosystem}/{name}` and `/blast-radius/{ecosystem}/{name}`, with the name as the rest of
  the path.
- **Rationale**: npm names contain `/`. With the fixed word first, a later `/package/{ecosystem}/{name}` cannot
  swallow these.
- **Alternatives**: `/package/{ecosystem}/{name}/graph`, which depends on the order the routes are declared.

## Finding the package

- **Decision**: Exact name first, then `names.lookup_key`, the rule search already uses.
- **Rationale**: PyPI treats `.`, `-` and `_` alike; a few old npm names have capitals.

## Levels and distances

- **Decision**: Shortest number of links (`single_source_shortest_path_length`). Dependents are the same walk on
  the reversed graph.
- **Rationale**: Lists each package once and ends on loops.

## More below the limit

- **Decision**: `truncated` is true when a listed package needs one that is not listed.

## Unknown dependencies

- **Decision**: Each package says `known`, `not loaded` (stub) or `not published`.
- **Rationale**: The spec requires unknown to differ from none.

## Development-only links

- **Decision**: Skip links marked development-only. None are stored today.
