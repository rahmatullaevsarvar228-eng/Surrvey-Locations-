"""Household Financial Survival. Run with: streamlit run app.py"""
import logging
from pathlib import Path

import streamlit as st

from ui import (dashboard, household, reports, settings, strategy_comparison,
                stress_testing)
from ui.common import go_to, init_state, tr
from ui.i18n import LANGUAGES

st.set_page_config(page_title="Household Financial Survival", page_icon=":material/savings:",
                   layout="wide")


PAGES = {
    "nav_dashboard": dashboard.page,
    "nav_profile": household.profile_page,
    "nav_income": household.income_page,
    "nav_savings": household.savings_page,
    "nav_loans": household.loans_page,
    "nav_stress": stress_testing.page,
    "nav_strategy": strategy_comparison.page,
    "nav_reports": reports.page,
    "nav_settings": settings.page,
}


ICONS = {
    "nav_dashboard": "dashboard", "nav_profile": "group",
    "nav_income": "payments", "nav_savings": "savings",
    "nav_loans": "account_balance", "nav_stress": "trending_down",
    "nav_strategy": "compare_arrows", "nav_reports": "download",
    "nav_settings": "settings",
}


def main() -> None:
    init_state()
    css = (Path(__file__).parent / "assets" / "styles.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    page = st.session_state.setdefault("w_page", "nav_dashboard")

    with st.sidebar:
        st.markdown(f'<div class="brand">{tr("app_title")}</div>',
                    unsafe_allow_html=True)
        if "w_lang" not in st.session_state:
            st.session_state.w_lang = st.session_state.lang
        st.radio("Language / Язык", list(LANGUAGES), format_func=LANGUAGES.get,
                 key="w_lang", horizontal=True, label_visibility="collapsed",
                 on_change=lambda: st.session_state.update(lang=st.session_state.w_lang))
        with st.container(key="nav"):
            for key in PAGES:
                st.button(tr(key), key=key, icon=f":material/{ICONS[key]}:",
                          type="primary" if key == page else "tertiary",
                          width="stretch", on_click=go_to, args=(key,))
        settings.reset_control()
        st.caption(tr("privacy_notice"))

    st.title(tr(page))
    try:
        PAGES[page]()
    except Exception as error:  # messages and tracebacks may contain user data
        logging.getLogger(__name__).error("Page %s failed: %s", page,
                                          type(error).__name__)
        st.error(tr("page_error"))
    st.divider()
    st.caption(tr("disclaimer"))


main()
