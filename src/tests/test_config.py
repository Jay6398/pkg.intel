from src import config


def test_defaults():
    assert config.DEFAULT_LIMIT == 100
    assert config.LIST_SIZE == 1500
    assert config.LIST_PATH.name == "packages.csv"
