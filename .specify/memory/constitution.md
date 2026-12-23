# Package Intelligence Constitution

## Core Principles

### I. Simple, Beginner-Friendly Python

- Code MUST run on Python 3.11 or newer.
- Functions MUST do one job, have clear names, and fit on about one screen (roughly 50 lines).
- Functions MUST take clear inputs and return a value instead of changing global state.
- Anything non-obvious MUST have a short comment explaining why it is there.
- The simplest solution that meets the spec MUST be chosen. Advanced language features and new
  dependencies need a written reason in the plan.

**Rationale**: The developer is new to Python and must be able to read and change every part of it.

### II. Modular by Responsibility

- Code MUST be grouped into modules by responsibility: `fetchers`, `db`, `risk`, `graph`, `search`
  and `ui`.
- UI files MUST only call functions from other modules. They MUST NOT contain database queries or
  business logic.
- All calls to external package APIs MUST live in `fetchers`.
- Repeated code MUST move into a shared helper.
- Risk-score weights and thresholds MUST live in one config file. Cleanup thresholds MUST live in
  settings, not in code.

**Rationale**: When an API, a weight or a screen changes, only one place needs to change.

### III. Every Feature Is Tested

- Every feature MUST have at least one automated test, and every module MUST have at least one
  small test.
- Tests for `fetchers` MUST use saved sample responses, not live network calls.
- All tests MUST pass before a feature is called done.

**Rationale**: Tests catch breakage early, and saved responses keep them fast and repeatable.

### IV. Database First, External Calls Controlled

- Normal search MUST read only from the database.
- The only live external call a user can trigger is the on-demand add. It MUST accept exact names
  only, validate them strictly, call only fixed registry hosts, be rate limited, and run in the
  background.
- Ingestion MUST be repeatable: running it twice MUST NOT create duplicates.
- Table changes MUST go through Alembic migrations, never manual edits.
- Risk scores MUST always be shown with the reasons behind them.

**Rationale**: Search stays fast, free API limits are respected, and abuse is contained.

### V. Secrets and Destructive Actions Are Guarded

- Secrets MUST live in `.env` locally, or in the host's secret store when deployed. They MUST NOT
  appear in code, logs or Git.
- `.env.example` MUST list every required variable, with placeholder values only.
- Any job that deletes data MUST have a dry-run mode, and MUST run in that mode first.
- Cleanup MUST NOT delete packages that are curated, pinned, added in the last 14 days, or
  depended on by other stored packages.

**Rationale**: A leaked password or a wrong deletion is far harder to fix than to prevent.

### VI. One Design System, Two Themes

- The UI MUST follow `docs/design.md` and the mockups in `docs/design/`. When they disagree, the
  mockup wins for layout and `docs/design.md` wins for exact values.
- Dark MUST be the default theme. A header toggle MUST switch to light and remember the choice.
- Components MUST take colours only from CSS variables. Raw hex values are allowed only where those
  variables are defined and in `.streamlit/config.toml`.
- Risk MUST be shown as a number, a label and a colour, never colour alone.
- Text contrast MUST be at least 4.5:1 in both themes.

**Rationale**: One source for colours keeps both themes consistent, readable and easy to change.

### VII. Prove It, Then Build One Feature at a Time

- The spike in section 15 of `docs/Package-Intelligence-Project.md` MUST be completed, and its
  results recorded, before building any feature that depends on it.
- A failed spike check MUST lead to a recorded decision before dependent work starts.
- Only one feature MUST be in progress at a time, and it MUST be shown running before the next one
  starts.

**Rationale**: Risky assumptions are cheapest to fix before anything is built on them.

## Technology and Cost Constraints

- **Cost**: Only free tools and free tiers are allowed. Paid services MUST NOT be added.
- **Database**: PostgreSQL with pgvector, accessed through SQLAlchemy, with Alembic for migrations.
  Development uses a local Postgres; hosting uses a free tier such as Supabase or Neon. The
  connection MUST come from `DATABASE_URL`, so moving between them needs no code change.
- **Application**: FastAPI for the API and Streamlit for the UI.
- **Analysis**: sentence-transformers (`all-MiniLM-L6-v2`) for embeddings and networkx for graphs.
- **Scheduled jobs**: GitHub Actions.
- **Scope**: PyPI and npm only in v1, with no user accounts.
- **Developer machine**: Windows. Written instructions MUST include PowerShell commands.

## Development Workflow and Quality Gates

1. Each feature follows this order: specify, clarify, plan, tasks, analyze, implement.
2. Each spec MUST cover one small feature that can be demonstrated on its own.
3. Each plan MUST include a check against this constitution. Any exception MUST be written in the
   plan with its reason and the simpler option that was rejected.
4. Problems reported by analyze MUST be fixed or explicitly accepted before implementation.
5. A feature is done when its tests pass, it has been shown running, its instructions are up to
   date, and it is committed.
6. New libraries and patterns MUST be explained in one or two plain sentences when first used.
7. Project decisions MUST be recorded in `docs/Package-Intelligence-Project.md`.

## Governance

- This constitution takes priority over other project documents when they conflict. The project
  document remains the source of truth for scope, architecture and data model.
- **Amendments**: Changes MUST be made through `/speckit-constitution`, approved by the project
  owner, and committed with a message that explains the reason.
- **Versioning**: MAJOR for removing or redefining a principle, MINOR for adding a principle or
  materially expanding one, PATCH for wording and clarifications.
- **Compliance**: Every plan and every review before merging MUST check these rules. Work that
  breaks a rule without a recorded exception MUST NOT be merged.
- Day-to-day guidance for Claude is in `CLAUDE.md`, which MUST stay consistent with this file.

**Version**: 1.0.0 | **Ratified**: 2026-12-23 | **Last Amended**: 2026-12-23
