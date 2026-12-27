"""Household Financial Survival — run with: streamlit run app.py"""
from pathlib import Path

import streamlit as st

from ui import dashboard, household, reports, strategy_comparison, stress_testing
from ui.common import init_state, tr
from ui.i18n import LANGUAGES, translate

st.set_page_config(page_title="Household Financial Survival", page_icon="🛟",
                   layout="wide")


def settings_page() -> None:
    st.radio(tr("language"), list(LANGUAGES), key="w_lang_settings",
             format_func=LANGUAGES.get, horizontal=True,
             index=list(LANGUAGES).index(st.session_state.lang),
             on_change=lambda: st.session_state.update(
                 lang=st.session_state.w_lang_settings,
                 w_lang=st.session_state.w_lang_settings))
    st.caption(tr("currency_note"))
    st.divider()
    sure = st.checkbox(tr("clear_confirm"), key="w_clear")
    if st.button(tr("clear_all"), disabled=not sure):
        lang = st.session_state.lang
        st.session_state.clear()
        st.session_state.lang = lang
        st.rerun()


PAGES = {
    "nav_dashboard": dashboard.page,
    "nav_profile": household.profile_page,
    "nav_income": household.income_page,
    "nav_savings": household.savings_page,
    "nav_loans": household.loans_page,
    "nav_stress": stress_testing.page,
    "nav_strategy": strategy_comparison.page,
    "nav_reports": reports.page,
    "nav_settings": settings_page,
}


def main() -> None:
    init_state()
    css = (Path(__file__).parent / "assets" / "styles.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

    with st.sidebar:
        st.markdown(f"### 🛟 {tr('app_title')}")
        if "w_lang" not in st.session_state:
            st.session_state.w_lang = st.session_state.lang
        st.radio("Language / Язык", list(LANGUAGES), format_func=LANGUAGES.get,
                 key="w_lang", horizontal=True, label_visibility="collapsed",
                 on_change=lambda: st.session_state.update(lang=st.session_state.w_lang))
        lang = st.session_state.lang
        page = st.radio("Navigation", list(PAGES), key="w_page",
                        format_func=lambda key: translate(lang, key),
                        label_visibility="collapsed")
        st.caption(tr("local_only"))

    st.title(tr(page))
    PAGES[page]()
    st.divider()
    st.caption(tr("disclaimer"))


main()
