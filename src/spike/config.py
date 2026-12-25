"""Fixed lists, addresses, limits and fallbacks for the spike."""

PYPI_PACKAGES = [
    "pandas", "polars", "duckdb", "numpy", "requests", "httpx", "aiohttp", "flask", "django",
    "fastapi", "python-dateutil", "arrow", "pendulum", "sqlalchemy", "pytest", "pydantic",
    "click", "rich", "beautifulsoup4", "pillow",
]

# "request" is included on purpose because npm marks it as deprecated.
NPM_PACKAGES = [
    "express", "koa", "fastify", "axios", "got", "node-fetch", "moment", "dayjs", "date-fns",
    "luxon", "lodash", "react", "vue", "typescript", "jest", "eslint", "chalk", "commander",
    "uuid", "request",
]

# Looked up only in OSV, to prove vulnerabilities and severity can be read.
KNOWN_VULNERABLE = ("pypi", "requests", "2.19.0")

# A query succeeds if any expected package is in the top results.
QUERIES = {
    "lightweight alternative to pandas": ["polars", "duckdb"],
    "Python equivalent of express": ["flask", "fastapi"],
    "HTTP client library": ["requests", "httpx", "aiohttp", "axios", "got", "node-fetch"],
    "date and time handling": [
        "python-dateutil", "arrow", "pendulum", "moment", "dayjs", "date-fns", "luxon",
    ],
    "web framework": ["flask", "django", "fastapi", "express", "koa", "fastify"],
}

# Where the data comes from. Fixed hosts: nothing a user types can change them.
PYPI_URL = "https://pypi.org"
NPM_URL = "https://registry.npmjs.org"
OSV_URL = "https://api.osv.dev/v1"

# Being polite to the sources (research.md section 4).
USER_AGENT = "package-intelligence-spike"
PAUSE_SECONDS = 0.5
TIMEOUT_SECONDS = 30
TRIES = 3

ESSENTIAL_FIELDS = ["name", "version", "summary", "dependencies", "last_release"]
OPTIONAL_FIELDS = [
    "keywords", "unpacked_size_mb", "maintainers", "deprecated", "vulnerabilities",
]

TOP_N = 5
MIN_QUERIES_MATCHED = 4
MAX_SEARCH_SECONDS = 1.0
MEMORY_LIMIT_MB = 1024
MEMORY_WARNING_MB = 900
MODEL_NAME = "all-MiniLM-L6-v2"

# Written into RESULTS.md, so a PASS is not read as proving more than it does.
NOT_PROVEN = [
    "Search: only 40 packages compete. Comparison queries (\"alternative to\", "
    "\"equivalent of\") can rank the named package or an unrelated one first.",
    "Database: a few rows with no search index, on this computer. A hosted database and "
    "access from GitHub Actions are untested (needed before M7).",
    "Memory: peak working set on Windows. Committed memory was about twice as high when "
    "measured on 2026-12-25, and a host limited to 512 MB may be too small.",
]

FALLBACKS = {
    "Package data": "Use deps.dev for the missing fields, or drop the field from v1.",
    "Search quality": "Add the first README paragraph to the text, or try another model.",
    "Database": "Check that local Postgres is running, or try Neon or Supabase.",
    "Memory": "Use a smaller model, a separate worker, or a host with more memory.",
}
