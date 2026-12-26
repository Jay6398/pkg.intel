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
