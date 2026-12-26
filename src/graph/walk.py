"""Plain graph questions. A link from a to b means "a needs b". No database code here."""
import networkx as nx  # a graph library: add points and links, then ask for distances


def levels_within(graph, root, limit):
    """{package: links from the root}, no further than the limit. The root is 0."""
    # "Shortest path length" counts each package once, at its nearest, so loops end too.
    return dict(nx.single_source_shortest_path_length(graph, root, cutoff=limit))


def more_below(graph, listed):
    """Whether a listed package needs one that is not listed."""
    return any(other not in listed for one in listed for other in graph.successors(one))


def links_between(graph, listed):
    """Every link whose two ends are both listed."""
    return list(graph.subgraph(listed).edges)


def dependents(graph, root):
    """{package: links to the root} for every package that needs it, directly or not."""
    # With every link turned round, "who needs it" is the same walk as "what it needs".
    distances = dict(nx.single_source_shortest_path_length(graph.reverse(copy=False), root))
    del distances[root]
    return distances
