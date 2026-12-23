# Package Intelligence: notes for Claude

## What this is
A web app that searches PyPI and npm packages in plain English and shows a risk score, dependency graph and alternatives. Full details are in `docs/Package-Intelligence-Project.md`.

## Read first
1. `docs/Package-Intelligence-Project.md` is the source of truth for scope, architecture, data model, risk score and milestones.
2. `docs/design.md` and the images in `docs/design/` define the look (Acid Night, dark neon).
3. `.specify/memory/constitution.md` holds the project rules once it exists.

## About the developer
- Windows machine, PowerShell.
- Beginner in Python, but knows programming concepts.
- Wants simple, readable code. Short functions, clear names, a comment on anything non-obvious.
- Explain new libraries or patterns in one or two plain sentences the first time they appear.

## Stack
- Python 3.11 or newer, with a `.venv` in the project root.
- FastAPI for the API, Streamlit for the UI (custom CSS, see `docs/design.md`).
- PostgreSQL with pgvector on Supabase, accessed with SQLAlchemy and Alembic.
- sentence-transformers (`all-MiniLM-L6-v2`) for embeddings, networkx for graph maths.
- GitHub Actions for scheduled jobs.

## Rules
- Free tiers only. Do not add paid services.
- Keep the risk score weights and thresholds in one config file.
- Secrets go in `.env`, which is never committed. Provide `.env.example`.
- On-demand package adds must validate names strictly and be rate limited.
- Cleanup never deletes curated, pinned, recently added, or depended-on packages. It runs in dry-run mode first.
- Keep code modular. Split it into small functions that each do one job, and group them into separate modules (for example: `fetchers`, `db`, `risk`, `graph`, `search`, `ui`). No long scripts and no big blocks of logic in one place.
- A function should fit on one screen, take clear inputs, and return a value instead of changing global state. Pull repeated code into a shared helper.
- UI files only call functions from other modules. They hold no database or business logic.
- Two themes, dark (default) and light, with a toggle. Colours come only from CSS variables, never hard-coded hex values. See `docs/design.md` section 10.
- Every feature gets at least one test.
- Work one milestone at a time. Run the app and show the result before moving on.
- Use Windows-friendly commands in instructions (PowerShell), not bash-only ones.

## Workflow
Follow Spec Kit order for each feature: specify, clarify, plan, tasks, analyze, implement. Keep each spec small and focused on one feature.
