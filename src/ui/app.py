"""The web page: python -m streamlit run src/ui/app.py

Streamlit runs this file again from the top after every click. The address says which view to show:
a package page when it has `package`, otherwise the search.
"""
import streamlit as st

from src.ui import api_client, components, links, package_view, search_view, theme


def data_date():
    """Asked once per visit. A failed answer is asked again next time."""
    if not st.session_state.get("updated"):
        st.session_state["updated"] = api_client.status()
    return st.session_state["updated"]


def top_bar(logo, back):
    """Logo on the left; data date, the way back and the theme toggle on the right."""
    icons = {"dark": ":material/dark_mode: Dark", "light": ":material/light_mode: Light"}
    with st.container(key="header", horizontal=True, vertical_alignment="center"):
        st.html(components.header(logo, data_date()))
        if back:
            st.html(components.back_button(back), width="content")
        # The words are hidden by styles.css, but screen readers still say them.
        st.segmented_control("Switch theme", list(theme.THEMES), key="theme", required=True,
                             format_func=icons.get, label_visibility="collapsed")


def main():
    st.set_page_config(page_title="pkg.intel", page_icon=str(theme.FAVICON), layout="wide")
    logo = theme.apply_theme()
    wanted = st.query_params.get("package")
    query, chip = st.query_params.get("q", ""), st.query_params.get("ecosystem")
    top_bar(logo, None if wanted is None else links.back_link(query, chip))
    if wanted is None:
        search_view.show()
    else:
        package_view.show(wanted, query, chip)


main()
