from src.jobs import check_search
from src.tests.fakes import FakeModel, store_package


def outcome(group, found, expected=("good",), left_out=(), seconds=0.1):
    return {"query": "q", "group": group, "expected": list(expected), "left_out": list(left_out),
            "names": found, "seconds": seconds}


def passed(outcomes):
    return {name: ok for name, ok, _ in check_search.judge(outcomes)}


GOOD = [outcome("ordinary", ["good"]), outcome("comparison", ["good"], left_out=["named"]),
        outcome("no_match", []), outcome("npm", ["npm:good"])]


def test_everything_passes():
    assert all(passed(GOOD).values()) and len(passed(GOOD)) == 6


def test_expected_must_be_in_the_first_five():
    late = ["a", "b", "c", "d", "e", "good"]
    assert passed(GOOD + [outcome("ordinary", late)])["SC-001"] is False
    assert passed(GOOD + [outcome("comparison", late)])["SC-003"] is False


def test_eight_of_ten_is_enough():
    mixed = [outcome("ordinary", ["good"])] * 8 + [outcome("ordinary", ["bad"])] * 2
    assert passed(mixed + GOOD[1:])["SC-001"] is True


def test_a_named_package_anywhere_fails():
    shown = outcome("comparison", ["good", "named"], left_out=["named"])
    assert passed(GOOD + [shown])["SC-002"] is False


def test_an_answer_to_a_no_match_query_fails():
    assert passed(GOOD + [outcome("no_match", ["something"])])["SC-004"] is False


def test_slow_queries_fail():
    assert passed(GOOD + [outcome("ordinary", ["good"], seconds=2)])["SC-005"] is False


def test_runs_the_queries_and_prints(engine, capsys):
    store_package(engine, "good", (1, 0))
    queries = [{"query": "colour", "group": "ordinary", "expected": ["good"], "left_out": []}]
    code = check_search.run(engine, FakeModel({"colour": (1, 0)}), queries)
    printed = capsys.readouterr().out
    assert code == 1  # there are no comparison or no-match queries to pass
    assert "good 1.00" in printed and "SC-001: PASS" in printed


def test_expected_answers_may_name_an_ecosystem():
    assert check_search.matches("npm:good", ["npm:good"]) and check_search.matches("npm:good", ["good"])
    assert not check_search.matches("pypi:good", ["npm:good"])


def test_the_npm_group_is_judged_on_its_own():
    wrong = [outcome("npm", ["pypi:good"], expected=["npm:good"])]
    assert passed(GOOD[:3] + wrong)["npm"] is False
    shown = outcome("npm", ["npm:good", "pypi:named"], expected=["npm:good"], left_out=["named"])
    assert passed(GOOD + [shown])["SC-002"] is False


def test_each_query_uses_its_ecosystem(engine):
    store_package(engine, "good", (1, 0))
    store_package(engine, "good", (1, 0), ecosystem="npm")
    item = {"query": "colour", "group": "ordinary", "expected": ["good"], "left_out": [],
            "ecosystem": "npm"}
    found = check_search.run_query(engine, FakeModel({"colour": (1, 0)}), item)
    assert found["names"] == ["npm:good"] and found["ecosystem"] == "npm"
