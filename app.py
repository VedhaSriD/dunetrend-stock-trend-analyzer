"""DuneTrend - Stock Price Trend Analyzer (Streamlit entry point).

Run with:  streamlit run app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st  # noqa: E402

import config  # noqa: E402
from models.portfolio import StockPortfolio  # noqa: E402
from services.exceptions import DataError  # noqa: E402
from ui import compare, overview, pattern_lab, portfolio_view, report  # noqa: E402
from ui.components import empty_state, notice  # noqa: E402
from ui.launch import render_launch  # noqa: E402
from ui.layout import AppContext, get_stock, inject_css, inject_motion_js, render_ticker_dock, render_top_bar, start_index  # noqa: E402

TABS = ["Overview", "Pattern Lab", "Portfolio", "Compare", "Report"]


def main() -> None:
    st.set_page_config(page_title=f"{config.APP_NAME} | Stock Trend Analyzer", page_icon="\U0001f3dc\ufe0f",
                       layout="wide", initial_sidebar_state="collapsed")
    inject_css()
    st.session_state.setdefault("launched", False)
    if not st.session_state["launched"]:
        render_launch()
        return

    st.session_state.setdefault("portfolio", StockPortfolio("My Portfolio"))
    bar = render_top_bar()

    try:
        with st.spinner("Loading price data..."):
            result = get_stock(bar.symbol, bar.live)
        stock, message = result.stock, result.notice
        st.session_state["last_valid_symbol"] = stock.symbol
    except DataError as exc:  # friendly error state + keep previous valid stock
        st.toast(str(exc), icon="\u26a0\ufe0f")
        if empty_state(
            f"Ticker '{bar.symbol}' not found. Try one of: {', '.join(config.SAMPLE_SYMBOLS)}.",
            retry_key="retry_ticker",
        ):
            st.session_state["sym_search"] = ""
            st.rerun()
        fallback_sym = st.session_state.get("last_valid_symbol", config.DEFAULT_SYMBOL)
        stock, message = get_stock(fallback_sym, False).stock, None
    if message:
        notice(message)
    is_live = bar.live and message is None
    if is_live:
        source_badge = "<span class='live-pulse'></span>Live data (yfinance)"
    elif stock.symbol in config.SAMPLE_SYMBOLS:
        source_badge = "Sample data"
    else:
        source_badge = "Cached / external data"
    last_dt = stock.dates()[-1] if len(stock) else "n/a"
    st.markdown(
        f"<div style='display:flex;justify-content:flex-end;margin:-0.2rem 0 0.35rem;'>"
        f"<span class='pill'>{source_badge} &middot; Updated {last_dt}</span></div>",
        unsafe_allow_html=True,
    )

    ctx = AppContext(stock, stock.symbol, bar.range_key, bar.live, start_index(stock, bar.range_key))
    tabs = st.tabs(TABS)
    for tab, module in zip(tabs, (overview, pattern_lab, portfolio_view, compare, report)):
        with tab:
            module.render(ctx)
    render_ticker_dock()
    inject_motion_js()


main()
