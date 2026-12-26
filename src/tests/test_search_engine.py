import pytest

from src import config
from src.db import risk_store
from src.search import engine as search_engine
from src.tests.fakes import FakeModel, store_package, vector

# The query "colour" points at (1, 0). Packages closer to that direction rank higher.
MODEL = FakeModel({"colour": (1, 0)})


@pytest.fixture(autouse=True)  # "autouse" runs it for every test in this file
def keep_every_result(monkeypatch):
    monkeypatch.setattr(config, "MIN_CLOSENESS", -1.0)


def add_three(engine):
    store_package(engine, "far", (0, 1), size_mb=0.1)
    store_package(engine, "near", (1, 0), size_mb=90.0)
    store_package(engine, "middle", (1, 1), size_mb=1.0)


def names(answer):
    return [result.name for result in answer.results]


def test_best_first_with_closeness(engine):
    add_three(engine)
    answer = search_engine.search(engine, MODEL, "colour", 10)
    assert names(answer) == ["near", "middle", "far"]
    assert answer.results[0].closeness == pytest.approx(1.0)
    assert answer.results[1].closeness == pytest.approx(0.707, abs=0.001)
    assert (answer.left_out, answer.unknown, answer.message) == ([], [], None)


def test_limit(engine):
    add_three(engine)
    assert names(search_engine.search(engine, MODEL, "colour", 2)) == ["near", "middle"]


def test_lightweight_does_not_sort_by_size(engine):
    add_three(engine)
    answer = search_engine.search(engine, MODEL, "lightweight colour", 10)
    assert names(answer) == ["near", "middle", "far"]


def test_unknown_values_stay_unknown(engine):
    store_package(engine, "bare", (1, 0), summary=None, size_mb=None, dependencies=None)
    result = search_engine.search(engine, MODEL, "colour", 10).results[0]
    assert (result.summary, result.size_mb, result.direct_dependency_count) == (None, None, None)


def test_a_name_on_its_own_lists_that_package_first(engine):
    add_three(engine)
    fake = FakeModel()
    answer = search_engine.search(engine, fake, "Far", 2)
    assert names(answer) == ["far", "middle"]
    assert answer.results[0].closeness == 1.0 and fake.texts == []  # stored numbers are used


def test_a_named_package_that_is_not_prepared_uses_the_words(engine):
    add_three(engine)
    store_package(engine, "colour")
    answer = search_engine.search(engine, MODEL, "colour", 10)
    assert names(answer) == ["near", "middle", "far"]


def test_nothing_prepared(engine):
    store_package(engine, "rich")
    with pytest.raises(search_engine.NotPrepared):
        search_engine.search(engine, MODEL, "colour", 10)


@pytest.mark.parametrize("left_out,unknown,found,expected", [
    ([], [], True, None),
    (["a"], [], True, "Left out a because you asked for an alternative to it."),
    (["a", "b"], [], True, "Left out a and b because you asked for alternatives to them."),
    (["a"], ["x"], False,
     "Left out a because you asked for an alternative to it. "
     "x is not a stored package, so the search used your words. "
     "No stored package matches this well."),
])
def test_message_joins_the_notes(left_out, unknown, found, expected):
    assert search_engine.build_message(left_out, unknown, found) == expected


def add_http(engine):
    store_package(engine, "requests", (1, 0), summary="web calls", keywords=["http"])
    store_package(engine, "httpx", (1, 0.1))
    store_package(engine, "other", (0, 1))


def test_an_alternative_leaves_the_named_package_out(engine):
    add_http(engine)
    fake = FakeModel({"web calls": (1, 0)})
    answer = search_engine.search(engine, fake, "alternative to requests", 10)
    assert names(answer) == ["httpx", "other"]
    assert fake.texts == ["web calls. http"]  # its description, without its name
    assert answer.left_out == ["requests"] and "Left out requests" in answer.message


def test_extra_words_are_compared_too(engine):
    add_http(engine)
    fake = FakeModel()
    search_engine.search(engine, fake, "alternative to requests with async support", 10)
    assert fake.texts == ["with async support. web calls. http"]


def test_two_named_packages_are_left_out(engine):
    add_http(engine)
    answer = search_engine.search(engine, FakeModel(), "alternative to requests and httpx", 10)
    assert names(answer) == ["other"] and answer.left_out == ["requests", "httpx"]


def test_a_named_package_without_a_description_uses_its_name(engine):
    store_package(engine, "protobuf", (1, 0), summary=None)
    store_package(engine, "other", (0, 1))
    fake = FakeModel()
    search_engine.search(engine, fake, "alternative to protobuf", 10)
    assert fake.texts == ["protobuf"]


def test_an_unknown_name_uses_the_words(engine):
    add_http(engine)
    fake = FakeModel()
    answer = search_engine.search(engine, fake, "alternative to express", 10)
    assert fake.texts == ["alternative to express"] and len(answer.results) == 3
    assert answer.unknown == ["express"] and "express is not a stored package" in answer.message


def test_a_package_name_used_as_a_word_leaves_nothing_out(engine):
    add_http(engine)
    answer = search_engine.search(engine, FakeModel(), "library for HTTP requests", 10)
    assert "requests" in names(answer) and answer.left_out == []


def test_nothing_close_enough(engine, monkeypatch):
    monkeypatch.setattr(config, "MIN_CLOSENESS", 0.5)
    store_package(engine, "far", (0, 1))
    answer = search_engine.search(engine, MODEL, "colour", 10)
    assert answer.results == [] and answer.message == "No stored package matches this well."


def test_only_close_packages_are_returned(engine, monkeypatch):
    monkeypatch.setattr(config, "MIN_CLOSENESS", 0.5)
    add_three(engine)
    assert names(search_engine.search(engine, MODEL, "colour", 10)) == ["near", "middle"]


def test_a_named_package_is_kept_when_the_others_are_dropped(engine, monkeypatch):
    monkeypatch.setattr(config, "MIN_CLOSENESS", 0.99)
    add_three(engine)
    assert names(search_engine.search(engine, FakeModel(), "far", 10)) == ["far"]


def add_two_ecosystems(engine):
    store_package(engine, "express", (1, 0), ecosystem="npm", summary="web server")
    store_package(engine, "koa", (1, 0.1), ecosystem="npm")
    store_package(engine, "fastapi", (1, 0.2))


def labels(answer):
    return [f"{result.ecosystem}:{result.name}" for result in answer.results]


def test_both_ecosystems_by_default(engine):
    add_two_ecosystems(engine)
    answer = search_engine.search(engine, MODEL, "colour", 10)
    assert labels(answer) == ["npm:express", "npm:koa", "pypi:fastapi"]


def test_the_setting_limits_the_results(engine):
    add_two_ecosystems(engine)
    answer = search_engine.search(engine, MODEL, "colour", 10, ecosystem="pypi")
    assert labels(answer) == ["pypi:fastapi"] and answer.message is None


def test_the_language_limits_the_results(engine):
    add_two_ecosystems(engine)
    fake = FakeModel({"web server": (1, 0)})
    answer = search_engine.search(engine, fake, "Python equivalent of express", 10)
    assert labels(answer) == ["pypi:fastapi"] and answer.left_out == ["express"]
    assert fake.texts == ["web server"]


def test_the_setting_wins_over_the_language(engine):
    add_two_ecosystems(engine)
    answer = search_engine.search(engine, FakeModel(), "Python equivalent of express", 10,
                                  ecosystem="npm")
    assert labels(answer) == ["npm:koa"]
    assert "language in the query was ignored" in answer.message


def test_a_name_in_both_comes_first_twice(engine):
    add_two_ecosystems(engine)
    store_package(engine, "express", (0, 1), summary="other thing")
    fake = FakeModel()
    answer = search_engine.search(engine, fake, "express", 10)
    assert labels(answer)[:2] == ["npm:express", "pypi:express"]
    assert [r.closeness for r in answer.results[:2]] == [1.0, 1.0]
    assert fake.texts == ["web server. other thing"]  # ranked against both descriptions
    assert labels(search_engine.search(engine, FakeModel(), "express", 1)) == ["npm:express"]


def test_a_comparison_leaves_the_name_out_of_both(engine):
    add_two_ecosystems(engine)
    store_package(engine, "express", (0, 1))
    answer = search_engine.search(engine, FakeModel(), "alternative to express", 10)
    assert sorted(labels(answer)) == ["npm:koa", "pypi:fastapi"]
    assert answer.left_out == ["express"]


def test_a_name_with_another_language(engine):
    add_two_ecosystems(engine)
    answer = search_engine.search(engine, FakeModel(), "express in Python", 10)
    assert labels(answer) == ["pypi:fastapi"]


def test_results_carry_the_risk_and_keep_their_order(engine):
    add_three(engine)
    reasons = [{"part": "maintainers", "points": 20, "text": "One maintainer"}]
    near = next(row for row in risk_store.checkable_packages(engine) if row.name == "near")
    risk_store.save_score(engine, near.id, 70, reasons)
    results = search_engine.search(engine, MODEL, "colour", 10).results
    assert [r.name for r in results] == ["near", "middle", "far"]
    assert (results[0].risk_score, results[0].risk_label) == (70, "high")
    assert results[0].risk_reasons == reasons
    assert (results[1].risk_score, results[1].risk_label, results[1].risk_reasons) == (
        None, "not scored", [])


def test_a_package_found_by_name_carries_its_risk(engine):
    add_three(engine)
    row = next(row for row in risk_store.checkable_packages(engine) if row.name == "far")
    risk_store.save_score(engine, row.id, 0, [])
    first = search_engine.search(engine, FakeModel(), "far", 2).results[0]
    assert (first.name, first.risk_score, first.risk_label) == ("far", 0, "low")


def test_similar_packages(engine, monkeypatch):
    monkeypatch.setattr(config, "MIN_CLOSENESS", 0.37)  # this file turns it off for other tests
    add_similar(engine)
    found = search_engine.similar(engine, "pypi", "rich", vector(1, 0), 10)
    # Itself, the npm package and the one below the cut-off are left out; closest first.
    assert [result.name for result in found] == ["near", "far", "farther", "farthest"]
    assert len(search_engine.similar(engine, "pypi", "rich", vector(1, 0), 3)) == 3


def test_similar_needs_an_embedding(engine):
    add_similar(engine)
    assert search_engine.similar(engine, "pypi", "rich", None, 3) == []


def add_similar(engine):
    store_package(engine, "rich", (1, 0))
    store_package(engine, "farthest", (0.6, 0.8))
    store_package(engine, "far", (0.8, 0.6))
    store_package(engine, "near", (1, 0.1))
    store_package(engine, "farther", (0.7, 0.7))
    store_package(engine, "unrelated", (0, 1))
    store_package(engine, "jsrich", (1, 0), ecosystem="npm")
