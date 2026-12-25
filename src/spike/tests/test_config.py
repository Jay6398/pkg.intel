from src.spike import config


def test_twenty_unique_packages_per_ecosystem():
    assert len(set(config.PYPI_PACKAGES)) == len(config.PYPI_PACKAGES) == 20
    assert len(set(config.NPM_PACKAGES)) == len(config.NPM_PACKAGES) == 20


def test_five_queries_and_every_answer_is_in_the_list():
    listed = set(config.PYPI_PACKAGES) | set(config.NPM_PACKAGES)
    assert len(config.QUERIES) == 5
    for expected in config.QUERIES.values():
        assert expected and set(expected) <= listed
