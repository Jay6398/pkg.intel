"""The graph card of the package page: two directions, a level choice and the notes."""
import streamlit as st

from src import config
from src.ui import components, graph_html, graph_layout

DIRECTIONS = ["Depends on", "Depended on by"]
LEVELS = list(range(1, config.GRAPH_MAX_LEVELS + 1))
STORED_ONLY = "Counts only the packages stored in this app."


def draw(root, nodes, links, key, ecosystem, kind, search, max_level=None):
    """The picture, its notes and the list. `search` is (query, chip) to come back to."""
    layout = graph_layout.build(root, nodes, links, key, max_level)
    shown = [node for node in nodes
             if node[key] > 0 and (max_level is None or node[key] <= max_level)]
    st.html(graph_html.drawing(layout, ecosystem, kind, *search))
    if layout.total > config.GRAPH_DRAW_LIMIT:
        st.html(components.message(
            f"Showing {config.GRAPH_DRAW_LIMIT} of {layout.total}. All are in the list below."))
    st.html(graph_html.listing(shown, key, ecosystem, *search))


def nothing_to_draw(root_status):
    """Unknown dependencies must not look like no dependencies."""
    if root_status == "known":
        return "It has no dependencies."
    return "Its dependencies are not known."


def not_loaded_note(nodes, levels):
    """A name-only package has no stored links, so the graph stops there. Say so."""
    count = sum(node["dependencies"] == "not loaded" for node in nodes
                if 0 < node["level"] <= levels)
    if not count:
        return None
    words = "is not loaded, so its" if count == 1 else "are not loaded, so their"
    return f"{count} of these {words} own dependencies are not shown."


def depends_on(reply, ecosystem, name, search):
    if reply.state != "ok":
        st.html(components.message(reply.message))
        return
    data = reply.data
    root = next(node for node in data["nodes"] if node["level"] == 0)
    if len(data["nodes"]) == 1:
        st.html(components.message(nothing_to_draw(root["dependencies"])))
        return
    st.session_state.setdefault("levels", LEVELS[-1])
    chosen = st.segmented_control("Levels", LEVELS, key="levels", required=True,
                                  format_func=lambda level: f"{level} level{'s' * (level > 1)}")
    draw(name, data["nodes"], data["links"], "level", ecosystem, "needs", search, chosen)
    if data["truncated"] or any(node["level"] > chosen for node in data["nodes"]):
        st.html(components.message("There are more levels below."))
    note = not_loaded_note(data["nodes"], chosen)
    if note:
        st.html(components.message(note))


def depended_on_by(reply, ecosystem, name, search):
    if reply.state != "ok":
        st.html(components.message(reply.message))
        return
    data = reply.data
    total = data["total"]
    if not total:
        st.html(components.message(f"No stored package depends on this. {STORED_ONLY}"))
        return
    words = "package depends" if total == 1 else "packages depend"
    st.html(components.message(
        f"{total} stored {words} on this, {data['direct']} directly. {STORED_ONLY}"))
    draw(name, data["packages"], data["links"], "distance", ecosystem, "needed", search)


def show(ecosystem, name, needs, needed, search):
    """`needs` and `needed` are functions that ask the API, so only the shown one is called."""
    with st.container(key="graph_card", border=True):
        st.session_state.setdefault("direction", DIRECTIONS[0])
        with st.container(horizontal=True, horizontal_alignment="distribute",
                          vertical_alignment="center"):
            st.html('<h2 class="card-title">Dependency graph</h2>', width="content")
            direction = st.segmented_control("Direction", DIRECTIONS, key="direction",
                                             required=True, label_visibility="collapsed")
        if direction == DIRECTIONS[0]:
            depends_on(needs(), ecosystem, name, search)
        else:
            depended_on_by(needed(), ecosystem, name, search)
