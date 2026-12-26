"""Settings for the app: addresses of the sources, limits and defaults."""
from pathlib import Path

ROOT_DIR = Path(__file__).parents[1]
LIST_PATH = ROOT_DIR / "data" / "packages.csv"

# Where the data comes from. Fixed hosts: nothing a user types can change them.
PYPI_URL = "https://pypi.org"
NPM_URL = "https://registry.npmjs.org"
NPM_DOWNLOADS_URL = "https://api.npmjs.org/downloads/point/last-week"
# npm package names ordered by how many packages depend on them. Read as text, never run.
NPM_RANKING_URL = "https://unpkg.com/npm-high-impact/lib/top-dependent.js"
ECOSYSTEMS = ("pypi", "npm")
OSV_URL = "https://api.osv.dev/v1"  # known vulnerabilities
DEPSDEV_URL = "https://api.deps.dev/v3"  # full dependency trees
# deps.dev takes a while to read a new release. This many earlier versions are tried instead.
MAX_EARLIER_VERSIONS = 20
TOP_PACKAGES_URL = "https://hugovk.dev/top-pypi-packages/top-pypi-packages.min.json"

# Being polite to the sources.
USER_AGENT = "package-intelligence"
PAUSE_SECONDS = 0.5
TIMEOUT_SECONDS = 30
TRIES = 3
MAX_RETRY_AFTER_SECONDS = 60

DEFAULT_LIMIT = 100  # packages loaded when no limit is given
LIST_SIZE = 1500  # names kept in the package list

# Search
MODEL_NAME = "all-MiniLM-L6-v2"
DEFAULT_RESULTS = 10
MAX_RESULTS = 50
MAX_QUERY_LENGTH = 200
MIN_CLOSENESS = 0.37  # below this is no good match; set from data/test_queries.json
TEST_QUERIES_PATH = ROOT_DIR / "data" / "test_queries.json"

GRAPH_MAX_LEVELS = 3  # how far a dependency graph goes; direct dependencies are level 1
GRAPH_DRAW_LIMIT = 40  # most packages drawn around one; all of them are listed
SIMILAR_COUNT = 3  # similar packages on a package page

# The page
API_URL = "http://127.0.0.1:8000"  # default only; the API_URL environment variable wins
SEARCH_TIMEOUT_SECONDS = 30
STATUS_TIMEOUT_SECONDS = 5
# The jobs whose last runs give the "data updated" date
UPDATE_JOBS = ("ingest", "refresh_risk")

# Dependencies are judged for one fixed system, so every computer gives the same answer.
REFERENCE_SYSTEM = {
    "python_version": "3.12", "python_full_version": "3.12.0", "sys_platform": "linux",
    "platform_system": "Linux", "platform_machine": "x86_64", "os_name": "posix",
    "implementation_name": "cpython", "platform_python_implementation": "CPython",
    "extra": "",
}
