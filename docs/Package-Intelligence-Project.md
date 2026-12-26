# Package Intelligence: Semantic Search + Dependency Graph for PyPI and npm

Project design document (v3). Built with Spec Kit, Python, PostgreSQL + pgvector. All tools and data sources are free.

Changes in v2: on-demand fetching of packages that are not stored yet, a `package_usage` table in the same database, and a biweekly cleanup job that evicts rarely used packages.

Changes in v3: a spike plan (milestone M0) to test the riskiest assumptions first, decisions on the open questions, and safety nets (sections 15 to 17).

---

## 1. Idea in one paragraph

Developers pick libraries by guesswork: a quick search, a glance at stars, and hope. This app lets them **search packages by meaning** ("a lightweight alternative to pandas", "Python equivalent of express") and then **see the risk behind a package**: how deep its dependency tree goes, how many maintainers it has, how stale it is, which known vulnerabilities affect it, and what else breaks if it is compromised. It covers both **PyPI (Python)** and **npm (JavaScript)** in one place.

## 2. Goals and non-goals

**Goals**

- Semantic search across PyPI and npm, including cross-ecosystem queries.
- A clear, explainable risk score per package.
- A dependency graph view with "blast radius" (who is affected if this package has a problem).
- Packages that are not stored yet can be added on demand.
- The database behaves like a cache: popular and recently used packages stay, unused ones are removed to make room.
- Runs at zero cost, deployable to production on free tiers.
- Beginner-friendly Python: simple, readable, well-commented code.

**Non-goals (v1)**

- Not a full vulnerability scanner for a user's own project.
- No user accounts or saved lists.
- No ecosystems beyond PyPI and npm.
- No live external calls during normal search. Search reads only the database. The one exception is the controlled, rate-limited on-demand add for an exact package name that is not stored yet.

## 3. Scope

- **Top ~1,500 packages per ecosystem** (about 3,000 total), ranked by downloads and dependents. These are the "curated" packages.
- Extra packages enter through the **on-demand add** and are tagged `source = on_demand`.
- Dependencies stored as **direct edges only**. Transitive dependencies are computed on demand, to a depth limit of about 3 levels.
- Package list lives in `packages.csv`, regenerated monthly.
- Database size is kept under control by a biweekly usage-based cleanup (see section 10).

## 4. Core features

| # | Feature | Description |
|---|---------|-------------|
| 1 | Semantic search | Type a natural-language query, get similar packages from either ecosystem. |
| 2 | Filters | Ecosystem, maximum size, maximum dependency count, minimum freshness. |
| 3 | Package page | Summary, size, versions, maintainers, vulnerabilities, risk score with explanation. |
| 4 | Dependency graph | Interactive graph of a package's dependencies (depth-limited). |
| 5 | Blast radius | Which packages in the dataset depend on this one, directly or indirectly. |
| 6 | Alternatives | "Similar but lighter / safer" suggestions using vector similarity plus risk and size. |
| 7 | Data freshness | UI shows when data was last updated. |
| 8 | On-demand add | Look up an exact package name that is not stored, and it is fetched, embedded and stored. |
| 9 | Usage tracking | Page views and lookups are counted per package. |
| 10 | Auto cleanup | Rarely used on-demand packages are removed when the database is nearly full. |
| 11 | Dark and light themes | Dark is the default. A toggle in the header switches to light and the choice is remembered. |
| 12 | Custom look | Gen Z dark neon design ("Acid Night") with glowing risk rings. Full rules are in `docs/design.md`. |

> **Design:** the visual design, colours, fonts, logo files and the light/dark theme rules are in `docs/design.md`. Mockups are in `docs/design/` and brand files are in `assets/brand/`.

## 5. Tech stack (all free)

| Layer | Choice |
|-------|--------|
| Language | Python 3.11+ |
| Backend API | FastAPI (with BackgroundTasks for on-demand adds) |
| Database | PostgreSQL with pgvector (Supabase or Neon free tier) |
| ORM and migrations | SQLAlchemy, Alembic |
| Embeddings | sentence-transformers (`all-MiniLM-L6-v2`, runs locally) |
| Graph analysis | networkx |
| UI | Streamlit, pyvis for graph display |
| Scheduling | GitHub Actions (cron) |
| Hosting | Streamlit Community Cloud (UI), Render or Railway (API) |
| Errors and logs | Sentry free tier (optional) |

## 6. Data sources

| Source | Used for | Cost |
|--------|----------|------|
| PyPI JSON API | Python package metadata and dependencies | Free, no key |
| npm registry API | JS package metadata and dependencies | Free, no key |
| npm downloads API | npm download counts | Free, no key |
| deps.dev API | Dependency data, both ecosystems | Free, no key |
| OSV.dev API | Vulnerabilities (batch endpoint) | Free, no key |
| GitHub API | Maintainers, last commit | Free with token |
| Top PyPI Packages (hugovk) | Ranked list of popular Python packages | Free |
| npm-high-impact (via unpkg.com) | npm names ranked by number of dependents | Free |

Confirm each endpoint's current format and limits in its docs before launch.

**Ranking npm (decided 2026-12-26):** by number of dependents, not downloads. The most-downloaded list is mostly
low-level helpers: `express` is 264th by downloads and 38th by dependents. npm rows in `packages.csv` therefore
have no download number.

**Ecosystem filter and language wording (decided 2026-12-26):** search takes an optional `ecosystem` (`pypi` or
`npm`). Without it, clear wording limits the results: "Python equivalent of…", "Node package…", "… in Python",
"… for Node". A word that only describes the task ("JavaScript parser") does not, except that "for <language>"
at the end of a query does. The filter wins over the wording, and the answer says so.

---

## 7. Architecture

```mermaid
flowchart TB
    subgraph Sources["Public data sources"]
        PYPI["PyPI API"]
        NPM["npm registry"]
        DEPS["deps.dev"]
        OSV["OSV.dev"]
        GH["GitHub API"]
    end

    subgraph Jobs["Scheduled jobs - GitHub Actions"]
        LIST["build_package_list.py<br/>monthly"]
        ING["ingest.py<br/>weekly"]
        VULN["vulnerability refresh<br/>daily"]
        CLEAN["cleanup job<br/>biweekly"]
    end

    subgraph DB["PostgreSQL + pgvector"]
        T1[("package<br/>metadata + embedding")]
        T2[("package_dependency")]
        T3[("vulnerability")]
        T4[("maintainer")]
        T5[("ingest_run")]
        T6[("package_usage")]
        T7[("fetch_job")]
        T8[("cleanup_run")]
    end

    subgraph API["FastAPI backend"]
        SEARCH["Search service<br/>embed query, find similar"]
        GRAPH["Graph service<br/>risk, depth, blast radius"]
        ADD["On-demand add<br/>background task"]
    end

    UI["Streamlit UI<br/>search, cards, pyvis graph"]
    USER(["Developer"])

    PYPI --> LIST
    NPM --> LIST
    LIST --> ING
    PYPI --> ING
    NPM --> ING
    DEPS --> ING
    GH --> ING
    OSV --> VULN

    ING --> T1
    ING --> T2
    ING --> T4
    ING --> T5
    VULN --> T3

    T1 --> SEARCH
    T2 --> GRAPH
    T3 --> GRAPH
    T4 --> GRAPH
    SEARCH --> UI
    GRAPH --> UI
    USER --> UI

    UI -->|"exact name not found"| ADD
    ADD --> PYPI
    ADD --> NPM
    ADD --> OSV
    ADD --> T1
    ADD --> T2
    ADD --> T3
    ADD --> T7

    UI -->|"page views"| T6
    CLEAN --> T6
    CLEAN -->|"delete least used"| T1
    CLEAN --> T8
```

**Key design rules**

1. Normal search reads only from the database. The only live external calls are the on-demand add: exact name only, validated, rate-limited, and run in the background.
2. Ingestion is idempotent: it uses upserts, skips unchanged packages, and embeds only new or changed ones.
3. The cleanup job only evicts packages with low usage. Curated packages, recently added packages, pinned packages, and packages that other stored packages depend on are protected by default.
4. Dependency edges stay within one ecosystem. Cross-ecosystem links come only from embedding similarity.
5. Usage counts live in their own table (`package_usage`), in the same database, so cleanup can join it with `package` in one query.

---

## 8. Data model (ER diagram)

```mermaid
erDiagram
    PACKAGE ||--o{ PACKAGE_DEPENDENCY : "depends on"
    PACKAGE ||--o{ PACKAGE_DEPENDENCY : "is required by"
    PACKAGE ||--o{ VULNERABILITY : "has"
    PACKAGE ||--o{ PACKAGE_MAINTAINER : "maintained by"
    MAINTAINER ||--o{ PACKAGE_MAINTAINER : "maintains"
    PACKAGE ||--o| PACKAGE_USAGE : "tracked by"
    PACKAGE |o--o{ FETCH_JOB : "created by"

    PACKAGE {
        int id PK
        string ecosystem "pypi or npm"
        string name "unique with ecosystem"
        string latest_version
        string summary
        string_array keywords
        vector embedding "384 dimensions"
        string embedded_from "model and text the embedding was made from"
        float size_mb
        int direct_dependency_count
        int dependents_count
        int weekly_downloads
        date last_release
        bool is_deprecated
        bool is_active
        bool is_stub "name only, not fetched yet"
        string source "curated or on_demand"
        bool is_pinned "never evict"
        datetime added_at
        float risk_score "0 to 100"
        json risk_reasons "points and a reason for each part"
        string vulns_version "version last checked for vulnerabilities"
        string tree_version "version whose dependency tree is stored"
        int tree_package_count "everything it pulls in"
        int tree_depth "levels"
        datetime updated_at
    }

    PACKAGE_DEPENDENCY {
        int id PK
        int package_id FK "the dependent"
        int depends_on_id FK "the dependency"
        string version_range
        bool is_dev_only
    }

    VULNERABILITY {
        int id PK
        int package_id FK
        string osv_id "unique with package_id"
        string severity "low to critical"
        string affected_versions
        string fixed_version
        date published
    }

    MAINTAINER {
        int id PK
        string username
        string source "pypi, npm or github"
        bool is_organisation "a team, not one person"
    }

    PACKAGE_MAINTAINER {
        int package_id FK
        int maintainer_id FK
    }

    PACKAGE_USAGE {
        int package_id PK "also FK"
        int view_count
        int search_hit_count
        datetime last_accessed_at
        datetime first_added_at
    }

    FETCH_JOB {
        int id PK
        string ecosystem
        string name
        int package_id FK "set when done"
        string status "pending, done or failed"
        string error_message
        string requested_by "hashed IP or session"
        datetime requested_at
        datetime finished_at
    }

    INGEST_RUN {
        int id PK
        string job_name
        datetime started_at
        datetime finished_at
        int packages_updated
        int new_vulnerabilities
        string status
    }

    CLEANUP_RUN {
        int id PK
        datetime started_at
        datetime finished_at
        bool dry_run
        int packages_deleted
        float db_size_before_mb
        float db_size_after_mb
        string status
    }
```

**Notes**

- `PACKAGE` has a unique constraint on (`ecosystem`, `name`).
- `embedding` uses the pgvector `vector` type, with an HNSW or IVFFlat index for fast similarity search.
- `PACKAGE_USAGE` has one row per package, created when the package is stored. Deleting a package cascades to its usage row, edges, vulnerabilities and maintainer links (`ON DELETE CASCADE`).
- `PACKAGE_DEPENDENCY.depends_on_id` may point to a package outside the stored set. Decided: store a stub row with `is_stub = true` (ecosystem and name only). Stubs are fetched fully only when someone opens them, and stubs that nothing references any more are removed by the cleanup job.
- `FETCH_JOB` rows give the UI something to poll while a background add runs. `package_id` is empty until the add succeeds.
- A vulnerability is unique per package and OSV ID, not per OSV ID alone, because one advisory can affect several packages (decided in the data foundation feature).
- An owning organisation is stored as a maintainer with `is_organisation = true`, next to any people, so a team is not counted as one person.
- A stub has no `source` until it is loaded in full.
- `embedded_from` lets preparation redo only new or changed packages, or all of them after a model change (decided in the search feature).
- `INGEST_RUN` and `CLEANUP_RUN` are logs. The UI reads `INGEST_RUN` to show "data last updated".

---

## 9. User journey

```mermaid
journey
    title Developer finds a safer library
    section Search
      Open app: 5: Developer
      Type query: 5: Developer
      Set filters: 4: Developer
      Scan results: 4: Developer
    section Evaluate
      Open package: 4: Developer
      Read risk score: 5: Developer
      View graph: 4: Developer
      Check vulnerabilities: 4: Developer
    section Decide
      Compare options: 4: Developer
      Copy install command: 5: Developer
```

The labels in the diagram are kept short so they fit. What each step means:

| Step | What happens |
|------|--------------|
| Type query | The developer writes a plain-English query, such as "lightweight alternative to pandas". |
| Set filters | Optional filters for ecosystem, maximum size, dependency count and freshness. |
| Scan results | Ranked package cards, each with size, dependency count and risk score. |
| Open package | The package page with summary, versions and maintainers. |
| Read risk score | The score with the reasons behind it. |
| View graph | The dependency graph, limited to about 3 levels. |
| Check vulnerabilities | Known issues plus the blast radius (which packages depend on it). |
| Compare options | Similar packages, shown by size and risk. |
| Copy install command | The developer picks a package and copies `pip install` or `npm install`. |

### Search request flow

```mermaid
sequenceDiagram
    actor Dev as Developer
    participant UI as Streamlit UI
    participant API as FastAPI
    participant EMB as Embedding model
    participant DB as PostgreSQL + pgvector

    Dev->>UI: Types "lightweight alternative to pandas"
    UI->>API: GET /search with query and filters
    API->>EMB: Embed query text
    EMB-->>API: Query vector
    API->>DB: Nearest-neighbour search plus filters
    DB-->>API: Top matching packages
    API-->>UI: Results with size, dependency count, risk score
    UI-->>Dev: Ranked package cards

    Dev->>UI: Opens a package
    UI->>API: GET /package/ecosystem/name
    API->>DB: Load package, vulnerabilities, maintainers, edges
    API->>DB: Increase view_count, set last_accessed_at
    DB-->>API: Rows
    API->>API: Build graph with networkx, compute depth and blast radius
    API-->>UI: Package detail and graph data
    UI-->>Dev: Page with risk explanation and pyvis graph
```

### On-demand add flow (package not stored yet)

```mermaid
sequenceDiagram
    actor Dev as Developer
    participant UI as Streamlit UI
    participant API as FastAPI
    participant DB as PostgreSQL + pgvector
    participant REG as PyPI or npm
    participant OSV as OSV.dev

    Dev->>UI: Enters an exact package name
    UI->>API: GET /package/ecosystem/name
    API->>DB: Look up package
    DB-->>API: Not found
    API->>API: Validate name format and check rate limits
    API->>DB: Create fetch_job with status pending
    API-->>UI: Accepted, job id
    Note over API: Background task starts
    API->>REG: Fetch metadata and dependencies
    REG-->>API: Package data or 404
    API->>OSV: Fetch vulnerabilities
    OSV-->>API: Advisories
    API->>API: Embed summary and compute risk score
    API->>DB: Upsert package, edges, vulnerabilities, usage row
    API->>DB: Mark fetch_job done
    UI->>API: Poll job status
    API-->>UI: Done
    UI->>API: GET /package/ecosystem/name
    API-->>UI: Package detail
    UI-->>Dev: Package page with a user-added badge
```

---

## 10. On-demand add and usage-based cleanup

### 10.1 On-demand add

Triggered only when a user looks up an **exact package name** that is not in the database. Semantic search never triggers it.

1. UI shows "Not tracked yet. Add it?"
2. API validates the name with a strict regex and only calls the fixed registry hosts. User-supplied URLs are never accepted.
3. API checks rate limits. If the package does not exist (404), it stops and the UI says so.
4. A `fetch_job` row is created and a FastAPI background task does the work, so the UI can show "Fetching..." and poll for status.
5. The task fetches metadata, dependencies and vulnerabilities, embeds the summary, computes the risk score, and **upserts** everything. The unique (`ecosystem`, `name`) constraint prevents duplicates when two users add the same package at once.
6. A `package_usage` row is created and `source` is set to `on_demand`.

**Safeguards**

| Risk | Safeguard |
|------|-----------|
| Someone scripts thousands of fake names | Rate limits per IP or session, an hourly and daily global cap on adds. |
| Fetch recursion explodes | Store only the direct dependency names as edges. Do not fetch each dependency. |
| Slow request | Background task plus status polling. |
| Embedding model memory in the API (about 300 to 500 MB) | Smaller model, a separate worker, or a host with more memory. Search by name can work before embedding finishes. |
| Stale data for added packages | Weekly and daily jobs refresh every stored package, not only curated ones. |

### 10.2 Usage tracking

Table `package_usage`, in the same database, one row per package:

| Column | Meaning |
|--------|---------|
| `view_count` | Times the package page was opened |
| `search_hit_count` | Times it was opened from results or looked up by exact name |
| `last_accessed_at` | Used for least-recently-used decisions |
| `first_added_at` | Protects new additions |

Rules: update counts atomically (`SET view_count = view_count + 1`). Count page opens and exact-name lookups, not mere appearances in a results list. Exclude your own testing visits.

**Keeping counts fresh:** `last_accessed_at` is never reset. `view_count` and `search_hit_count` are reset to 0 for the surviving packages right after each cleanup run, never before it. The next cleanup then compares usage over the last two weeks only, so a package that was popular months ago does not stay protected forever. The table has one row per package, so it stays tiny whatever the traffic. Optional alternative: halve the counts every week (`view_count = view_count / 2`) so old views fade out gradually.

### 10.3 Biweekly cleanup job

```mermaid
flowchart TD
    A["Cleanup job starts"] --> B{"DB size above 80% of limit?"}
    B -- No --> C["Log and stop"]
    B -- Yes --> D["List candidates that are not protected"]
    D --> E["Sort by last_accessed_at, then view_count"]
    E --> F["Delete least used until size is about 60%"]
    F --> G["Cascade delete edges, vulnerabilities, maintainer links"]
    G --> H["Remove orphaned maintainers"]
    H --> I["Write cleanup_run log"]
    I --> R["Reset view counts to 0 for surviving packages"]
    R --> J["Next weekly ingest refills from the ranked list"]
```

**Protected by default (configurable in one settings file):**

- Curated top-list packages (`source = curated`)
- Packages added in the last 14 days
- Packages with `is_pinned = true`
- Packages that other stored packages depend on

**Other rules**

- Run in **dry-run mode** for the first few runs: log what would be deleted, delete nothing, and do not reset the counters.
- Reset the usage counters only **after** the deletion step, never before, or every package would look unused.
- Thresholds (80% trigger, 60% target, 14-day grace period) live in settings, not in code.
- A deleted package that is searched again is simply fetched again by the on-demand add.
- After cleanup, the next weekly ingest loads the next-ranked packages from `packages.csv` until the space fills again.

---

## 11. Risk score (initial design)

A score from 0 (low risk) to 100 (high risk), always shown with the reasons behind it. Each part is normalised to 0 to 1, then weighted. These weights are a starting point to tune later.

| Signal | Weight | What it measures |
|--------|--------|------------------|
| Open vulnerabilities | 35% | Count and severity of known issues in the latest version |
| Maintainer concentration | 20% | One maintainer scores higher risk than several |
| Staleness | 20% | Time since the last release |
| Dependency depth | 15% | Size and depth of the transitive dependency tree |
| Deprecation | 10% | Marked deprecated or archived |

```python
def risk_score(vuln, maintainers, staleness, depth, deprecated):
    # every input is already scaled between 0 and 1
    score = (
        0.35 * vuln
        + 0.20 * maintainers
        + 0.20 * staleness
        + 0.15 * depth
        + 0.10 * deprecated
    )
    return round(score * 100)
```

**How each part is measured (decided 2026-12-26).** All numbers are in `src/risk/config.py`.

- Vulnerabilities: points per open one (critical 35, high 25, medium or unknown 15, low 5), capped at 35.
- Maintainers: one is all 20 points, two is half, three or more or an organisation is none.
- Staleness: none up to 1 year since the last release, rising to all at 3 years.
- Depth: packages in the tree (up to 50) and levels (up to 5), averaged. From deps.dev, using an earlier
  version if it has not read the current one yet.
- Deprecation: all or nothing.
- A part that cannot be measured is left out and the others are scaled up; the reason says so.
- An open critical vulnerability makes the score at least 67 (high), a high one at least 34 (medium).
- The score is a whole number. Labels: low 0 to 33, medium 34 to 66, high 67 to 100.

**Blast radius** is shown separately, not mixed into the score. It measures impact (how many packages depend on this one), whereas the score measures likelihood of trouble.

**Graph and blast radius (decided 2026-12-26).** `GET /graph/{ecosystem}/{name}` goes 3 levels deep
(`GRAPH_MAX_LEVELS`). Name-only stubs are end points marked "not loaded" and are not fetched to expand them.
`GET /blast-radius/{ecosystem}/{name}` has no level limit and counts stored packages only. npm links include
required peer dependencies.

**Search page (decided 2026-12-26).** The Streamlit page in `src/ui/` reads only through the API. `/search` results carry the last release date, and `GET /status` gives the date the data was last updated: the older of the latest package load and the latest risk check, counting partial runs but not failed ones. The theme is saved in a cookie, and the query and ecosystem are kept in the page address.

**Package page (decided 2026-12-26).** `GET /packages/{ecosystem}/{name}` gives one package's facts, maintainers,
open vulnerabilities (only when the latest version was checked) and the 3 closest packages above the search
cut-off. `/blast-radius` also returns its links. The page is chosen by `?package=` in the address, and the name is
checked before it is used. The graph draws at most 40 packages and lists them all.

---

## 12. Ingestion and scheduling

| Job | Frequency | Does |
|-----|-----------|------|
| `build_package_list.py` | Monthly | Rebuilds `packages.csv` from the ranked sources, commits it. |
| `ingest.py` | Weekly | Fetches metadata, dependencies, maintainers for all stored packages. Embeds new or changed ones. Upserts rows. Recomputes risk scores. Loads the next-ranked curated packages if there is space. Logs an `ingest_run`. |
| Vulnerability refresh | Daily | Batch-queries OSV.dev, updates `vulnerability`. |
| Cleanup job | Biweekly | Evicts least used, unprotected packages if the database is above the size threshold. Logs a `cleanup_run`. |
| On-demand add | When needed | Background task in the API (section 10.1). |

Rules: polite delays between calls, retries on failure, a `User-Agent` header, secrets (`DATABASE_URL`, GitHub token) stored as environment variables or GitHub Secrets. The first full load is run manually on a local machine.

Example GitHub Actions schedules:

```yaml
# weekly ingest
on:
  schedule:
    - cron: "0 2 * * 0"   # Sundays 02:00 UTC
  workflow_dispatch:
```

```yaml
# biweekly cleanup: runs on the 1st and 15th of each month
on:
  schedule:
    - cron: "0 3 1,15 * *"
  workflow_dispatch:
```

---

## 13. Build plan with Spec Kit

### Setup

```
pip install uv
uv tool install specify-cli --from git+https://github.com/github/spec-kit.git
specify init package-intelligence --ai claude
cd package-intelligence
git init
python -m venv .venv
```

Activate the environment (Windows: `.venv\Scripts\activate`), then run the Spec Kit commands in Claude Code, in this order:

1. `/speckit.constitution`
2. `/speckit.specify`
3. `/speckit.clarify`
4. `/speckit.plan`
5. `/speckit.tasks`
6. `/speckit.analyze` (optional)
7. `/speckit.implement` (one phase at a time)

### Prompt: constitution

> Beginner-friendly Python. Simple, readable code with short functions and comments. No advanced language features. Fetch external data ahead of time and store it. The only live external calls allowed are the controlled on-demand add of a missing package, which must be validated, rate-limited and run in the background. Free tools only. Minimal dependencies. Every module has a small test. Secrets only in environment variables. Destructive jobs must support a dry-run mode. All external API fetching lives in one module, tested with saved sample responses.

### Prompt: specify

> A package intelligence app for Python (PyPI) and JavaScript (npm) packages. Users search by meaning (e.g. "a lightweight alternative to pandas" or "Python equivalent of express"), across or within ecosystems, with filters for size, dependency count and freshness. Results show size, dependency count and a risk score with reasons. Users can open a package to see its dependency graph, maintainers and known vulnerabilities, and see which packages would be affected by a vulnerability (blast radius). Data comes from PyPI, npm, deps.dev, OSV.dev and the GitHub API, starting with the top 1,500 packages of each ecosystem, refreshed on a schedule. If a user looks up an exact package name that is not stored, the app fetches it on demand (validated and rate-limited), stores it and embeds it. The app counts views per package in a separate table, and a biweekly cleanup removes rarely used on-demand packages when the database is nearly full, then refills from the ranked list.

### Prompt: plan

> Python, FastAPI backend, PostgreSQL with pgvector (Supabase), SQLAlchemy and Alembic migrations, sentence-transformers for embeddings, networkx for graph analysis (depth, blast radius), Streamlit UI with pyvis for graph display. A single idempotent ingest.py script using upserts, skipping unchanged packages and embedding only new or changed ones. Weekly ingestion, daily vulnerability refresh and a biweekly cleanup job with GitHub Actions cron. On-demand add runs as a FastAPI background task with a fetch_job status table and rate limiting. A package_usage table in the same database counts views, and the cleanup job evicts least recently used non-protected packages when the database exceeds 80 percent of its limit, down to about 60 percent, with a dry-run mode, and resets the view counters of surviving packages after each run (last_accessed_at is never reset). Runs are recorded in ingest_run and cleanup_run tables. Dependencies that point to packages not yet stored are saved as stub rows (is_stub) and fetched fully only when opened. "Lighter" means install size plus direct dependency count, shown on every card. Risk-score weights live in one config file. Secrets in environment variables.

### Suggested milestones

| Milestone | Outcome |
|-----------|---------|
| M0 | Spike: test the APIs, embedding quality, memory use and the database (section 15). |
| M1 | Database schema and migrations; PyPI-only ingestion for about 100 packages. |
| M2 | Embeddings and semantic search endpoint. |
| M3 | Add npm ingestion using the same loader. |
| M4 | Vulnerabilities, dependency edges, risk score. |
| M5 | Graph service: depth and blast radius. |
| M6 | Streamlit UI: search, package page, graph. |
| M7 | Scale to 1,500 per ecosystem; scheduled jobs. |
| M8 | On-demand add with fetch_job status and rate limits. |
| M9 | Usage tracking and biweekly cleanup (dry run first). |
| M10 | Deploy, add error tracking, write the README. |

Get PyPI working end to end first. npm then becomes an addition, not a restart.

---

## 14. Risks and open questions

| Risk or question | Plan |
|------------------|------|
| API rate limits | Delays, retries, GitHub token, store everything locally. Tested in the spike (section 15). |
| npm dependency trees are huge | Direct edges only, depth-limited traversal. |
| Edges pointing outside the stored set | Decided: stub rows with an `is_stub` flag (section 16). |
| "Lighter" is vague | Decided: install size plus direct dependency count, shown on every card (section 16). |
| Free-tier database limits (about 500 MB) | Usage-based cleanup keeps size under control. |
| Free tiers sleep when idle | Document it; first load may be slow. |
| Risk-score weights are subjective | Show the reasons, keep weights in one config file, tune later. |
| API formats or terms change | Check docs before launch; keep fetching code in one module. |
| Abuse of the on-demand add | Strict name validation, rate limits, global caps, background jobs. |
| Cleanup deletes something useful | Protected list, grace period, dry-run mode, run logs. |
| Embedding model memory inside the API | Smaller model, separate worker, or more memory. Measured in the spike (section 15). |

## 15. Spike plan (milestone M0)

Before the real build, spend one to two days on throwaway scripts in a `src/spike/` folder. The goal is to prove the riskiest assumptions cheaply. Write the results in `src/spike/RESULTS.md` and update this document.

| # | Experiment | Pass if | If it fails |
|---|------------|---------|-------------|
| 1 | **APIs:** fetch 20 PyPI and 20 npm packages (metadata and dependencies) and their OSV vulnerabilities with severity, with polite delays. | Every call returns data, no rate-limit errors, and the fields you need exist. | Use deps.dev for the missing fields, or drop the field from v1. |
| 2 | **Embedding quality:** embed those 40 summaries and run 5 test queries, such as "lightweight alternative to pandas", "Python equivalent of express", "HTTP client library", "date and time handling", "web framework". | The expected package appears in the top 5 for at least 4 of the 5 queries. | Add keywords or the first README paragraph to the embedded text, or try another model. |
| 3 | **Memory:** load the embedding model and embed one text while watching RAM. | The API process stays under about 1 GB. | Use a smaller model, a separate embedding worker, or a host with more memory. |
| 4 | **Database:** use the local Postgres with pgvector, insert the fetched packages, run one similarity query. | Every fetched package is stored, and the query returns in under a second. | Check that local Postgres is running, or try Neon or Supabase. |

### Results (run 2026-12-25)

All four passed. The latest full run is in `src/spike/RESULTS.md`.

| # | Experiment | Result | Measured |
|---|------------|--------|----------|
| 1 | APIs | Pass | 40 of 40 packages, no failed requests or rate limits. 14 have no keywords. |
| 2 | Embedding quality | Pass | 5 of 5 queries. First expected package at ranks 2, 3, 1, 1, 1. |
| 3 | Memory | Pass | About 513 MB peak working set on Windows. Peak committed memory was 992 MB (measured once). |
| 4 | Database | Pass | 40 rows stored, one search in under 5 ms, no index. |

No decision in section 16 changed.

**What this does not prove, to handle in later features:**

- **Comparison queries (M2):** "lightweight alternative to pandas" returns `pandas` first, and "Python equivalent of express" returns `requests` first and `flask` third. Search needs a way to handle a package named in the query.
- **Hosting memory (M10):** a host limited to 512 MB may be too small. Measure again on the real host before choosing it.
- **Scale (M7):** 40 rows say little about search quality or speed with about 3,000 packages.
- **Download size (feature 2):** reading PyPI package sizes downloaded 10.2 MB for 20 packages. At that rate, 1,500 packages would be roughly 750 MB.

### Data foundation results (run 2026-12-26)

The first 100 packages of the ranked list are loaded from PyPI: all 100 succeeded and every size was measured, with 113 dependency links and 2 stubs. The load took 3 minutes 26 seconds (10 of the packages were already stored). A second run took 2 minutes 32 seconds and left every count unchanged.

**Postponed (decided 2026-12-25):** testing a hosted database (Supabase or Neon), and connecting to it from GitHub Actions, is not part of the spike. Development uses local Postgres, so nothing before the scheduled jobs needs it. It must be tested, and the result recorded here, before M7 starts.

### Search results (run 2026-12-26)

100 packages prepared in 37 seconds; a second run prepared none. Only 32 of the 100 publish keywords. The test queries are in `data/test_queries.json`, written before the first search. The minimum closeness was then set to **0.37** from their scores, so the no-match figure is somewhat optimistic.

| Criterion | Target | Measured |
|---|---|---|
| Ordinary queries with an expected package in the top 5 | 8 of 10 | Pass, 10 of 12 |
| Comparisons that leave the named package out | all | Pass, 12 of 12 |
| Comparisons with an expected alternative in the top 5 | 8 of 10 | **Fail, 8 of 12** |
| No-match queries that say so | 4 of 5 | Pass, 6 of 6 |
| Queries answered in under 1 second | 95% | Pass, 30 of 30 |

- **Comparisons:** the misses are attrs (pydantic), starlette (fastapi), pandas (numpy, pyarrow) and pyyaml (tomlkit). No cut-off changes this. Short summaries and few real alternatives among 100 packages are the likely causes.
- **Accepted for now (decided 2026-12-26):** the failed comparison target does not block this feature. Run `check_search` again when more packages are loaded, then decide whether to embed more text or try another model.
- **Cut-off cost:** "encrypt and decrypt data" and "open and resize images" return nothing, although `cryptography` and `pillow` are stored.

**Open question for the data foundation feature:** size without dependencies can mislead. `polars` measures 4.7 MB because its main code is in a separate dependency, while `pandas` measures 41.5 MB. Decide how "lighter" (section 16) handles this.

All four passed, so M1 can start.

### npm results (run 2026-12-26)

100 npm packages loaded next to the 100 PyPI ones, with none failing, and a second load changed no counts. Both
ecosystems load in about 6 minutes. 4 npm packages publish no size.

| Criterion | Target | Measured |
|---|---|---|
| npm and cross-ecosystem queries with an expected package in the top 5 | 8 of 10 | Pass, 13 of 14 |
| Queries answered in under 1 second | 95% | Pass, 44 of 44 |
| The earlier PyPI queries, limited to PyPI | as before | Unchanged, including the comparison miss (8 of 12) |

- **Weak answers:** "Python equivalent of express" puts `fastapi` fourth, behind three HTTP clients, and
  "JavaScript alternative to pytest" returns nothing. Run `check_search` again when more packages are loaded.
- **Before loading 1,500 per ecosystem (M7):** npm registry documents can be large (`next` is 32 MB), and weekly
  downloads are fetched one package at a time.
- **Stubs:** 100 npm packages created 533 stubs.

### Risk score results (run 2026-12-26)

200 packages checked and scored in 4 minutes 5 seconds from scratch; a repeat check takes about 2 minutes and
rescoring 1.3 seconds. 3 packages have an open vulnerability (`request`, `vue-template-compiler`, `pillow`), and 10 packages
compared with OSV's single-package lookup all matched. Scores: none high, 22 medium, 178 low.

- **New releases:** deps.dev had no tree for 54 of 200 (releases from about the last two weeks). Decided: use
  the newest earlier version it knows and name it in the reason. Depth is now known for all 200.
- **Before loading 1,500 per ecosystem (M7):** at this rate a first run would take about an hour.
- **Weights:** still to be reviewed (`specs/005-risk-score/review.md`).

### Graph results (run 2026-12-26)

Both answers were correct for 5 packages per ecosystem, checked against a separate database walk of the links.
All 735 stored packages (200 loaded, 535 stubs) answered both without an error, and no data changed.

| Criterion | Target | Measured |
|---|---|---|
| Requests answered in under 1 second | 95% | Pass, 1,470 of 1,470 (95th percentile 54 ms, slowest 255 ms) |

- **Shallow npm graphs:** `react-scripts` lists 179 dependencies, 158 of them not loaded. `truncated` is false there,
  because nothing is stored below a stub.
- **Before M7:** each request reads one ecosystem's whole graph. Time it again with 1,500 packages per ecosystem.

### Search page results (run 2026-12-26)

| Criterion | Target | Measured |
|---|---|---|
| Searches showing cards within 2 seconds | 95% | Pass, 44 of 44 queries (95th percentile 0.03 s from the API; 0.11 to 0.15 s in the browser for three) |
| Text contrast in both themes, including over the blurred blobs | 4.5:1 | Pass, lowest measured 4.59:1 |
| Usable at 360px wide | no sideways scrolling | Pass |

- All 530 tests pass.
- Checked in headless Edge only. Not yet tried in other browsers or with a screen reader.
- **Weak comparisons show on the page:** "a lightweight alternative to pandas" returns `tzdata` and `jinja2`. This
  is the comparison miss recorded under search results.

### Package page results (run 2026-12-26)

| Criterion | Target | Measured |
|---|---|---|
| Package facts answered within 2 seconds | 95% | Pass, 95th percentile 0.061 s, slowest 0.091 s |
| Every stored package opens | all | Pass, 735 of 735 through all three API addresses |
| Values match the database | 5 per ecosystem | Pass, 10 of 10 |
| Text contrast in both themes | 4.5:1 | Pass, lowest measured 5.16:1 |
| Usable at 360px wide | no sideways scrolling | Pass |

- All 607 tests pass.
- Checked in headless Edge only. Not tried in other browsers or with a screen reader.
- **Shallow graphs:** `request` pulls in 46 packages, but only its 20 direct ones are stored as links, 19 of them
  name-only. The page says how many are not loaded.

---

## 16. Decisions on open questions

| Question | Decision | Why |
|----------|----------|-----|
| Dependency edges that point outside the stored set | Save a **stub row** (`is_stub = true`, ecosystem and name only). Fetch it fully only when someone opens it. The cleanup job removes stubs that nothing references. | The graph stays complete without fetching everything, and stubs are tiny. |
| What "lighter" means | **Install size plus direct dependency count**, shown on every package card. | Simple, measurable, and explainable to users. |
| Risk-score weights | Use the weights in section 11, kept in **one config file**. Tune them after reviewing about 20 real packages. | The weights are subjective, so keep them adjustable and always show the reasons. |
| What gets embedded | **Name, summary and keywords.** Skip full READMEs in v1. | Smaller and faster. Revisit only if the spike queries (section 15) fail. |

---

## 17. Safety nets

- **One fetching module.** All external API calls live in one place (for example `fetchers/`), with tests that use saved sample responses. If an API changes, one module breaks, not the whole app.
- **On-demand add ships with limits on.** Rate limits, strict name validation and exact names only, from the first version.
- **Cleanup stays in dry-run** until you have reviewed a few `cleanup_run` logs.
- **Visibility.** A health-check endpoint and a "data last updated" label in the UI.
- **Build in milestone order.** Do not start the cleanup job (M9) until search (M2) and the UI (M6) work.
- **Commit often.** Commit after every Spec Kit phase, and keep one small test per module.
- **Write decisions down.** Record each decision in this document so it is not debated twice.

---

## 18. Definition of done (v1)

- A user can search by meaning and get relevant PyPI and npm results.
- Every result shows size, dependency count and risk score with reasons.
- A package page shows maintainers, vulnerabilities, a dependency graph and blast radius.
- An exact package name that is not stored can be added on demand and then viewed.
- Views are counted, and the biweekly cleanup keeps the database under its size target without removing protected packages.
- Data refreshes automatically, and the UI shows when it last updated.
- The app is deployed on free tiers with a public link and a README.
- The spike checks in section 15 passed before the main build started, and the results are recorded.
