import networkx as nx

from src.graph import walk

# a needs b and e, b needs c, c needs d, d needs f. So f is 4 links below a.
CHAIN = nx.DiGraph([("a", "b"), ("b", "c"), ("c", "d"), ("d", "f"), ("a", "e"), ("e", "c")])


def test_shortest_levels_up_to_the_limit():
    assert walk.levels_within(CHAIN, "a", 3) == {"a": 0, "b": 1, "e": 1, "c": 2, "d": 3}


def test_more_below_only_when_something_is_left_out():
    assert walk.more_below(CHAIN, walk.levels_within(CHAIN, "a", 3))
    assert not walk.more_below(CHAIN, walk.levels_within(CHAIN, "a", 4))


def test_all_links_between_listed_packages():
    listed = walk.levels_within(CHAIN, "a", 2)
    assert sorted(walk.links_between(CHAIN, listed)) == [
        ("a", "b"), ("a", "e"), ("b", "c"), ("e", "c")]


def test_loop_ends():
    loop = nx.DiGraph([("a", "b"), ("b", "a")])
    listed = walk.levels_within(loop, "a", 3)
    assert listed == {"a": 0, "b": 1} and not walk.more_below(loop, listed)


def test_package_alone():
    graph = nx.DiGraph()
    graph.add_node("a")
    assert walk.levels_within(graph, "a", 3) == {"a": 0}
    assert walk.links_between(graph, {"a": 0}) == []


def test_dependents_with_shortest_distance_and_no_limit():
    assert walk.dependents(CHAIN, "f") == {"d": 1, "c": 2, "b": 3, "e": 3, "a": 4}
    assert walk.dependents(CHAIN, "a") == {}


def test_dependents_of_a_loop_leave_the_root_out():
    loop = nx.DiGraph([("a", "b"), ("b", "a")])
    assert walk.dependents(loop, "a") == {"b": 1}
