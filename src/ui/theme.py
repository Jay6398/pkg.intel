"""Loads the page's styles. The light theme and its toggle come with User Story 4."""
from pathlib import Path

import streamlit as st

STYLES = Path(__file__).with_name("styles.css")


def apply_theme():
    # st.html puts the styles on the page itself, not in a separate frame.
    st.html(f"<style>{STYLES.read_text(encoding='utf-8')}</style>")
