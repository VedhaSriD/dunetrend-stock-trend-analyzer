"""Report tab: preview the one-page summary and export PNG / PDF."""
from __future__ import annotations

import streamlit as st

from reports.exporter import ReportExporter
from ui.components import card, empty_state
from ui.layout import AppContext


@st.cache_data(ttl=3600, show_spinner="Rendering report...")
def _render(symbol: str, range_key: str, live: bool, start: int, _stock) -> tuple[bytes, bytes]:
    exporter = ReportExporter(_stock, start, range_key)
    return exporter.to_bytes("png"), exporter.to_bytes("pdf")


def render(ctx: AppContext) -> None:
    if len(ctx.stock) < 30:
        empty_state("Need at least 30 days of data to build a report.")
        return
    png, pdf = _render(ctx.symbol, ctx.range_key, ctx.live, ctx.start, ctx.stock)
    left, right = st.columns([1.1, 1.9], gap="medium")
    with left:
        with card("rp_actions", "Export report", note=f"{ctx.symbol} | {ctx.range_key}"):
            st.markdown("<div class='card-note'>A one-page summary with KPIs, charts, trend gauge and pattern counts. Also handy for your project screenshots.</div>", unsafe_allow_html=True)
            st.download_button("Export PNG", png, file_name=f"dunetrend_{ctx.symbol}_{ctx.range_key}.png", mime="image/png", type="primary", width="stretch", key="rp_png")
            st.download_button("Export PDF", pdf, file_name=f"dunetrend_{ctx.symbol}_{ctx.range_key}.pdf", mime="application/pdf", width="stretch", key="rp_pdf")
    with right:
        with card("rp_preview", "Preview"):
            st.image(png, width="stretch")
