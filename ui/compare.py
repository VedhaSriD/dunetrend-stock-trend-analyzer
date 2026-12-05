"""Compare tab: normalised performance and ranking table."""
from __future__ import annotations

import streamlit as st

import config
from models.stock import align_closes
from services.exceptions import DataError
from ui.components import card, empty_state, html_table, notice, pct, tone_of
from ui.layout import AppContext, get_stock
from visuals.charts import ChartFactory


def render(ctx: AppContext) -> None:
    options = list(dict.fromkeys(list(config.SAMPLE_SYMBOLS) + [ctx.symbol]))
    default = [s for s in dict.fromkeys([ctx.symbol, "MSFT", "TSLA"]) if s in options][:3]
    with card("cp_pick", "Compare stocks", note="choose 2 to 5"):
        picks = st.multiselect("Stocks", options, default=default, max_selections=5, key="cp_picks", label_visibility="collapsed")
    if len(picks) < 2:
        empty_state("Select at least two stocks to compare.")
        return

    stocks = []
    for sym in picks:
        try:
            stocks.append(get_stock(sym, ctx.live).stock)
        except DataError as exc:
            notice(f"Skipped {sym}: {exc}")
    if len(stocks) < 2:
        empty_state("Could not load enough stocks to compare.")
        return

    days = ctx.days
    with card("cp_chart"):
        st.pyplot(ChartFactory.compare(stocks, days))

    dates, series = align_closes(stocks, days)
    rows = []
    for s in stocks:
        closes = series[s.symbol]
        if len(closes) < 3:
            continue
        window = s.slice(dates[0], dates[-1])
        rows.append((s.symbol, window.total_return(), window.volatility(n=len(window)), window.max_drawdown(), s.trend_score(), s.trend_label()))
    rows.sort(key=lambda r: r[1], reverse=True)
    with card("cp_table", "Ranking", note=f"{ctx.range_key} window, aligned on common dates"):
        table = [
            [f"#{i}  {sym}", (pct(ret), tone_of(ret)), pct(vol, signed=False), (pct(dd), "down"), f"{score:.0f}", label]
            for i, (sym, ret, vol, dd, score, label) in enumerate(rows, 1)
        ]
        st.markdown(html_table(["Stock", "Return", "Volatility", "Max drawdown", "Trend score", "Label"], table, right_from=1), unsafe_allow_html=True)

    with card("cp_screener", "Watchlist Screener", note="all sample tickers ranked; click Open to inspect"):
        sort_by = st.selectbox("Sort by", ["Trend score", "Return", "Volatility"], key="cp_sort", label_visibility="collapsed")
        scr_rows = []
        for sym in config.SAMPLE_SYMBOLS:
            try:
                st_obj = get_stock(sym, ctx.live).stock
                w_start = max(0, len(st_obj) - (days or len(st_obj)))
                vw = st_obj[w_start:]
                scr_rows.append((sym, st_obj.trend_score(), vw.total_return(), vw.volatility(n=len(vw)), st_obj.trend_label()))
            except DataError:
                continue
        key_idx = {"Trend score": 1, "Return": 2, "Volatility": 3}[sort_by]
        scr_rows.sort(key=lambda r: r[key_idx], reverse=(sort_by != "Volatility"))
        scr_table = [
            [sym, f"{sc:.0f}/100", (pct(rt), tone_of(rt)), pct(vl, signed=False), lbl]
            for sym, sc, rt, vl, lbl in scr_rows
        ]
        st.markdown(html_table(["Ticker", "Trend score", f"Return ({ctx.range_key})", "Volatility", "Label"], scr_table, right_from=1), unsafe_allow_html=True)
        c1, c2 = st.columns([3, 1])
        open_sym = c1.selectbox("Open stock", [r[0] for r in scr_rows], key="cp_open_sym", label_visibility="collapsed")
        if c2.button("Open stock", key="cp_open_btn"):
            st.session_state["sym_pick"] = open_sym
            st.session_state["sym_search"] = ""
            st.rerun()
