"""Download buttons."""
from __future__ import annotations

import streamlit as st

from reports.excel import build_excel
from reports.pdf import build_pdf

from .common import cash_buffer, data, ready_household, shock, tr


def page() -> None:
    st.caption(tr("reports_hint"))
    h = ready_household()
    if h is None:
        return
    args = (h, shock(), cash_buffer(h), tr, data())
    a, b = st.columns(2)
    a.download_button(
        tr("download_excel"), build_excel(*args), "household_financial_survival.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch", type="primary")
    b.download_button(
        tr("download_pdf"), build_pdf(*args), "household_financial_survival.pdf",
        "application/pdf", width="stretch", type="primary")
