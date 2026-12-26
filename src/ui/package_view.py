"""The package view. It asks the API for one package and draws it."""
from datetime import date

import streamlit as st

from src.ui import api_client, components, graph_view, links, package_parts

NOT_TRACKED = "This package is not tracked."


def kept_reply(what, ask, ecosystem, name):
    """The API's reply. A good one is kept, so switching theme or tab does not ask again."""
    kept = st.session_state.setdefault("replies", {})
    key = (what, ecosystem, name)
    if key in kept:
        return kept[key]
    with st.spinner("Loading..."):
        reply = ask(ecosystem, name)
    if reply.state == "ok":
        kept[key] = reply
    return reply


def draw(details, search):
    ecosystem, name = details["ecosystem"], details["name"]

    def needs():
        return kept_reply("graph", api_client.graph, ecosystem, name)

    def needed():
        return kept_reply("blast", api_client.blast_radius, ecosystem, name)

    if not details["loaded"]:
        st.html(package_parts.heading(details))
        st.html(components.message(package_parts.NAME_ONLY))
        with st.container(key="graph_card", border=True):
            st.html('<h2 class="card-title">Depended on by</h2>')
            graph_view.depended_on_by(needed(), ecosystem, name, search)
        return
    with st.container(key="top"):
        st.html(package_parts.heading(details))
        st.html(package_parts.install_box(details))
    st.html(package_parts.COPY_SCRIPT, unsafe_allow_javascript=True)
    st.html(package_parts.tiles(details, date.today()))
    graph_side, score_side = st.columns([2, 1])
    with graph_side:
        graph_view.show(ecosystem, name, needs, needed, search)
    score_side.html(package_parts.score_card(details["risk_reasons"]))
    left, right = st.columns([2, 1])
    left.html(package_parts.vulnerability_card(details))
    right.html(package_parts.maintainer_card(details["maintainers"]))
    st.html(package_parts.similar_row(details["similar"], ecosystem, *search))


def show(wanted, query, chip):
    """`wanted` comes from the address, so it is checked before it goes anywhere."""
    parsed = links.parse_package(wanted)
    if parsed is None:
        st.html(components.message(NOT_TRACKED))
        return
    reply = kept_reply("package", api_client.package, *parsed)
    if reply.state == "ok":
        draw(reply.data, (query, chip))
    else:
        st.html(components.message(reply.message))
