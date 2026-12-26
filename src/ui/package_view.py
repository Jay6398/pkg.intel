"""The package view. It asks the API for one package and draws it."""
from datetime import date

import streamlit as st

from src.ui import api_client, components, links, package_parts

NOT_TRACKED = "This package is not tracked."


def get_details(ecosystem, name):
    """The API's reply. A good one is kept, so switching theme does not ask again."""
    kept = st.session_state.get("details")
    if kept and kept[0] == (ecosystem, name):
        return kept[1]
    with st.spinner("Loading..."):
        reply = api_client.package(ecosystem, name)
    st.session_state["details"] = ((ecosystem, name), reply) if reply.state == "ok" else None
    return reply


def draw(details):
    if not details["loaded"]:
        st.html(package_parts.heading(details))
        st.html(components.message(package_parts.NAME_ONLY))
        return
    with st.container(key="top"):
        st.html(package_parts.heading(details))
        st.html(package_parts.install_box(details))
    st.html(package_parts.COPY_SCRIPT, unsafe_allow_javascript=True)
    st.html(package_parts.tiles(details, date.today()))
    st.html(package_parts.score_card(details["risk_reasons"]))


def show(wanted, query, chip):
    """`wanted` comes from the address, so it is checked before it goes anywhere."""
    parsed = links.parse_package(wanted)
    if parsed is None:
        st.html(components.message(NOT_TRACKED))
        return
    reply = get_details(*parsed)
    if reply.state == "ok":
        draw(reply.data)
    else:
        st.html(components.message(reply.message))
