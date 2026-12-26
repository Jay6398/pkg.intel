"""Dark or light: which one, remembering it, and loading the styles.

The choice is saved in a cookie, a small value the browser keeps and sends back on the next visit.
"""
from pathlib import Path

import streamlit as st

STYLES = Path(__file__).with_name("styles.css")  # the colour variables and the search view
PACKAGE_STYLES = Path(__file__).with_name("package.css")
BRAND = Path(__file__).parents[2] / "assets" / "brand"
LOGOS = BRAND / "svg"
FAVICON = BRAND / "favicon" / "favicon-48.png"  # the browser tab's icon, the same in both themes
THEMES = ("dark", "light")
ONE_YEAR = 60 * 60 * 24 * 365  # seconds


def choose(saved):
    """Anything that is not "light" means dark."""
    return "light" if saved == "light" else "dark"


def cookie_script(theme):
    # choose() again: only the words "dark" or "light" can ever end up inside the script.
    return (f"<script>document.cookie='theme={choose(theme)}; path=/; max-age={ONE_YEAR}; "
            "SameSite=Lax'</script>")


def current():
    """The toggle keeps its value in st.session_state["theme"]. A new visit reads the cookie.

    Read before the toggle is drawn, so a click changes the colours in the same run.
    """
    if "theme" not in st.session_state:
        st.session_state["theme"] = choose(st.context.cookies.get("theme"))
    return choose(st.session_state["theme"])


def apply_theme():
    """Load the styles and save the choice. Returns the logo file that suits the theme."""
    theme = current()
    # st.html puts the styles on the page itself, not in a separate frame.
    css = "".join(path.read_text(encoding="utf-8") for path in (STYLES, PACKAGE_STYLES))
    st.html(f"<style>{css}</style>")
    with st.container(key="setup"):  # takes no room on the page
        # styles.css switches to the light colours when it sees data-theme="light".
        st.html(f'<span data-theme="{theme}" hidden></span>')
        st.html(cookie_script(theme), unsafe_allow_javascript=True)
    return LOGOS / f"logo-horizontal-{theme}-mode.svg"
