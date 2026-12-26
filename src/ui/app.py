"""The search page: python -m streamlit run src/ui/app.py

Streamlit runs this file again from the top after every click. Two things are kept between runs:
the address (the submitted query and ecosystem) and `st.session_state` (the last good answer).
"""
from datetime import date

import streamlit as st

from src.ui import api_client, components, theme

CHOICES = {"All": None, "PyPI": "pypi", "npm": "npm"}


def fill_from_address():
    """On a new visit, fill the box and the chips from the address."""
    if "query" not in st.session_state:
        st.session_state["query"] = st.query_params.get("q", "")
    if "ecosystem" not in st.session_state:
        asked = st.query_params.get("ecosystem")
        known = [label for label, value in CHOICES.items() if value == asked]
        st.session_state["ecosystem"] = known[0] if known else "All"


def search_form():
    """The box and button. True when Search was pressed, also with the Enter key."""
    with st.form("search", border=True):
        box, button = st.columns([6, 1], vertical_alignment="center")
        box.text_input("Search for a package", key="query", label_visibility="collapsed",
                       placeholder="a lightweight alternative to pandas")
        return button.form_submit_button("Search →")


def remember_in_address(submitted, ecosystem):
    """Keep the submitted query and the choice, so a refresh or a shared link repeats them."""
    if submitted:
        st.query_params["q"] = st.session_state["query"].strip()
    if ecosystem:
        st.query_params["ecosystem"] = ecosystem
    else:
        st.query_params.pop("ecosystem", None)


def get_reply(query, ecosystem, ask_again):
    """The API's reply. A good one is kept, so other clicks do not search again."""
    kept = st.session_state.get("answer")
    if kept and kept[0] == (query, ecosystem) and not ask_again:
        return kept[1]
    reply = api_client.search(query, ecosystem)
    st.session_state["answer"] = ((query, ecosystem), reply) if reply.state == "ok" else None
    return reply


def show(reply):
    if reply.state != "ok":
        st.html(components.message(reply.message))
        return
    results = reply.data["results"]
    if reply.data.get("message"):
        st.html(components.message(reply.data["message"]))
    if results:
        st.html(components.match_count(len(results)))
        st.html(components.card_grid(results, date.today()))


def main():
    st.set_page_config(page_title="pkg.intel", layout="wide")
    theme.apply_theme()
    fill_from_address()
    st.html(components.hero())
    submitted = search_form()
    choice = st.segmented_control("Ecosystem", list(CHOICES), key="ecosystem", required=True,
                                  label_visibility="collapsed")
    ecosystem = CHOICES[choice]
    remember_in_address(submitted, ecosystem)
    query = st.query_params.get("q", "")
    if query:
        show(get_reply(query, ecosystem, submitted))


main()
