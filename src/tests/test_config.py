from src import config


def test_defaults():
    assert config.DEFAULT_LIMIT == 100
    assert config.LIST_SIZE == 1500
    assert config.LIST_PATH.name == "packages.csv"


def test_search_defaults():
    assert 1 <= config.DEFAULT_RESULTS <= config.MAX_RESULTS == 50
    assert config.MAX_QUERY_LENGTH == 200
    assert 0 < config.MIN_CLOSENESS < 1
    assert config.TEST_QUERIES_PATH.name == "test_queries.json"


def test_ecosystems_and_fixed_npm_addresses():
    assert config.ECOSYSTEMS == ("pypi", "npm")
    for url in (config.NPM_URL, config.NPM_DOWNLOADS_URL, config.NPM_RANKING_URL):
        assert url.startswith("https://")


def test_fixed_risk_data_addresses():
    assert config.OSV_URL == "https://api.osv.dev/v1"
    assert config.DEPSDEV_URL == "https://api.deps.dev/v3"


def test_graph_level_limit():
    assert config.GRAPH_MAX_LEVELS == 3
