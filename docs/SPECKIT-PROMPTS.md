# Spec Kit prompts

Paste these in the Claude Code panel in VS Code, in order. Do one feature at a time. After each feature, run the app, check it, and commit.

Command order for every feature:

1. `/speckit.specify`
2. `/speckit.clarify` (answer the questions briefly)
3. `/speckit.plan`
4. `/speckit.tasks`
5. `/speckit.analyze` (read it, fix anything it flags)
6. `/speckit.implement`

Then commit:

```powershell
git add .
git commit -m "feature name"
git push
```

## Step 0: once per project

### `/speckit.constitution`

```
Create the project rules for Package Intelligence. Read docs/Package-Intelligence-Project.md, docs/design.md and CLAUDE.md first.

Rules:
- Python 3.11 or newer. Code must be simple and beginner friendly: short functions, clear names, comments on anything non-obvious.
- Code must be modular. Small single-purpose functions, grouped into separate modules (fetchers, db, risk, graph, search, ui). UI files only call functions from other modules and hold no database or business logic. No function longer than about one screen.
- Postgres with pgvector via SQLAlchemy and Alembic. Free tiers only.
- The UI follows docs/design.md and the mockups in docs/design/. Dark theme is the default, with a light theme and a toggle. Colours come only from CSS variables.
- Every feature has at least one test.
- Secrets live in .env, never in code or git.
- Follow the spike plan (section 15 of the project doc) before building features that depend on it.
- Work one feature at a time and show it running before moving on.
```

## Feature 1: spike (M0)

### `/speckit.specify`

```
Feasibility spike for Package Intelligence, as described in section 15 of docs/Package-Intelligence-Project.md. Four small checks, each as a simple script with a clear pass or fail printout:
1. API check: fetch metadata for 20 PyPI and 20 npm packages and report what fields are missing.
2. Embedding quality: embed package summaries with all-MiniLM-L6-v2 and run 5 test queries. Pass if the expected package is in the top 5 for at least 4 queries.
3. Memory check: confirm the embedding model runs in under about 1 GB of memory.
4. Database check: connect to the local Postgres database (address in .env), enable pgvector, store a few embeddings and run one similarity query.
The result is a short report in the terminal. No UI.
```

### `/speckit.plan`

```
Use Python scripts in a spike/ folder. Libraries: requests, sentence-transformers, psycopg or SQLAlchemy, pgvector. Read the connection string from .env. Keep each check in its own function and its own file.
```

## Feature 2: data foundation

### `/speckit.specify`

```
Set up the database and the loading of package data. Create the tables from the data model in section 8 of docs/Package-Intelligence-Project.md. Load packages listed in a packages.csv file (top packages for PyPI and npm). For each package store summary, size, dependencies, maintainers, vulnerabilities and an embedding made from name, summary and keywords. Missing dependencies become stub rows. The loader must be repeatable (running it twice does not duplicate data), must report progress, and must be able to load only a small number of packages for testing (a limit option).
```

### `/speckit.plan`

```
SQLAlchemy models and Alembic migrations. Data sources: PyPI JSON API, npm registry, deps.dev, OSV.dev. One module per source. A single ingest command that calls them. Embeddings with sentence-transformers.
```

## Feature 3: app shell and theme

### `/speckit.specify`

```
Create the Streamlit app shell: header with logo and the theme toggle, a footer line showing when data was last updated, and the page layout. Dark theme is the default, with a light theme and a toggle that remembers the choice. Follow docs/design.md section 10 and the images dark-search.png, light-search.png and theme-toggle.png in docs/design/. Use the logo files from assets/brand/ and favicon.ico. No search yet.
```

### `/speckit.plan`

```
Streamlit with a custom CSS file (app/styles.css) using CSS variables for both themes, and a theme module with an apply_theme function. Keep .streamlit/config.toml on the dark theme. Hide Streamlit's own theme menu.
```

## Feature 4: semantic search

### `/speckit.specify`

```
A user types a plain-English description of a package and sees ranked results from PyPI and npm. Each result card shows a risk ring, name, ecosystem tag, one-line summary, and a line with install size, dependency count and last release. Filters: ecosystem, max size, max dependencies, last release. Search reads only from the database. Match the layout in docs/design/dark-search.png and light-search.png.
```

### `/speckit.plan`

```
FastAPI endpoint for search and a Streamlit page that calls it. Vector similarity query with pgvector, filters applied in the same query. HTML snippets for the risk ring and cards live in app/components.py as small functions.
```

## Feature 5: package page and risk score

### `/speckit.specify`

```
A package page showing: name, ecosystem, install command with a copy button, four key numbers (risk score, install size, dependencies, last release), a dependency graph with a "depends on" and "depended on by" switch and a depth choice, a "why this score" breakdown, known vulnerabilities, maintainers, and similar alternatives. The risk score follows section 11 of the project doc, with weights in one config file. Match docs/design/dark-package.png and light-package.png.
```

### `/speckit.plan`

```
networkx for graph calculations (depth up to 3, blast radius) and pyvis for the graph display. Risk score in its own module with weights read from a config file.
```

## Feature 6: add a missing package

### `/speckit.specify`

```
When a package is not in the database, show a "not tracked yet" state where the user can add it by exact name. Strict name validation and rate limiting. The fetch runs in the background with visible progress steps, and the page checks the job status until it finishes, then opens the package page. Show a clear "not found" state when the registry has no such package. Follow section 10 of the project doc. Newly added packages are tagged as on-demand and count their views.
```

### `/speckit.plan`

```
FastAPI BackgroundTasks, a fetch_job status table, a package_usage table in the same database. Reuse the ingestion functions from the data foundation feature.
```

## Feature 7: cleanup and scheduling

### `/speckit.specify`

```
A cleanup job that runs every two weeks. It only starts if the database is above 80% of its limit, then removes the least recently used on-demand packages down to about 60%. Never delete curated packages, pinned packages, packages added in the last 14 days, or packages that other stored packages depend on. It must have a dry-run mode that only prints what would be deleted. View counters reset after a cleanup, but the last-accessed time never resets. Also add scheduled jobs for weekly ingest, daily vulnerability refresh and monthly package-list rebuild, as in section 12 of the project doc.
```

### `/speckit.plan`

```
GitHub Actions workflows with cron schedules. The cleanup logic lives in its own module and is called by a small command.
```

## Final steps

- Fill in README.md with the real commands.
- Deploy: Streamlit Community Cloud for the UI, Supabase for the database, GitHub Actions for the jobs.
- Check the definition of done in section 18 of the project doc.
