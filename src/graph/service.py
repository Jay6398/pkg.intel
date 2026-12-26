"""Finds a stored package and puts an answer about it together."""
import networkx as nx

from src import config
from src.db import graph_store
from src.graph import walk
from src.risk import score as risk
from src.search import names

DATASET_NOTE = "Counts only the packages stored in this app."


class NotTracked(Exception):
    """No stored package has this name."""


def build_graph(packages, links):
    """A "DiGraph" is a graph whose links have a direction."""
    graph = nx.DiGraph()
    graph.add_nodes_from(row.id for row in packages)
    graph.add_edges_from(links)
    return graph


def find(packages, ecosystem, name):
    """The stored package meant by this name: exactly, else by the ecosystem's naming rules."""
    for row in packages:
        if row.name == name:
            return row
    key = names.lookup_key(ecosystem, name)
    for row in packages:
        if names.lookup_key(ecosystem, row.name) == key:
            return row
    raise NotTracked(name)


def dependencies_status(row):
    """Unknown dependencies must not look like no dependencies."""
    if row.is_stub:
        return "not loaded"
    return "not published" if row.direct_dependency_count is None else "known"


def describe(row):
    """What every answer says about one package."""
    total = None if row.risk_score is None else int(row.risk_score)
    return {
        "name": row.name,
        "version": row.latest_version,
        "dependencies": dependencies_status(row),
        "risk_score": total,
        "risk_label": risk.label(total),
        "risk_reasons": row.risk_reasons or [],
    }


def load(engine, ecosystem, name):
    """(graph of the ecosystem, {id: row}, the row asked for)."""
    packages, links = graph_store.read_graph(engine, ecosystem)
    root = find(packages, ecosystem, name)
    return build_graph(packages, links), {row.id: row for row in packages}, root


def dependency_graph(engine, ecosystem, name):
    """What the package needs, what those need, and so on up to the level limit."""
    graph, rows, root = load(engine, ecosystem, name)
    levels = walk.levels_within(graph, root.id, config.GRAPH_MAX_LEVELS)
    nodes = [{**describe(rows[one]), "level": level} for one, level in levels.items()]
    links = [{"from": rows[a].name, "to": rows[b].name}
             for a, b in walk.links_between(graph, levels)]
    return {
        "ecosystem": ecosystem,
        "root": root.name,
        "max_levels": config.GRAPH_MAX_LEVELS,
        "truncated": walk.more_below(graph, levels),
        "nodes": sorted(nodes, key=lambda node: (node["level"], node["name"])),
        "links": sorted(links, key=lambda link: (link["from"], link["to"])),
    }


def blast_radius(engine, ecosystem, name):
    """Every stored package that needs this one, directly or through others."""
    graph, rows, root = load(engine, ecosystem, name)
    distances = walk.dependents(graph, root.id)
    found = [{**describe(rows[one]), "distance": distance}
             for one, distance in distances.items()]
    links = [{"from": rows[a].name, "to": rows[b].name}
             for a, b in walk.links_between(graph, [root.id, *distances])]
    return {
        "ecosystem": ecosystem,
        "package": describe(root),
        "total": len(found),
        "direct": sum(distance == 1 for distance in distances.values()),
        "packages": sorted(found, key=lambda node: (node["distance"], node["name"])),
        "links": sorted(links, key=lambda link: (link["from"], link["to"])),
        "note": DATASET_NOTE,
    }
