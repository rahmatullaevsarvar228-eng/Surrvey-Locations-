"""Privacy information and the session reset control."""
from __future__ import annotations

import streamlit as st

from .common import tr


def reset_all() -> None:
    """Forget everything entered in this session; keep language and page."""
    keep = {key: st.session_state[key] for key in ("lang", "w_page")
            if key in st.session_state}
    st.session_state.clear()
    st.session_state.update(keep)


def reset_control() -> None:
    with st.popover(tr("reset_all"), width="stretch"):
        st.markdown(tr("reset_question"))
        st.button(tr("reset_confirm"), key="reset_confirm", type="primary",
                  on_click=reset_all, width="stretch")


def page() -> None:
    st.subheader(tr("privacy"))
    for key in ("privacy_cloud", "privacy_storage", "privacy_limits", "privacy_reset"):
        st.markdown(f"- {tr(key)}")
