"""Pattern Lab: pick a pattern, tune parameters, see markers, code and backtest."""
from __future__ import annotations

import streamlit as st

import config
from analysis.backtest import backtest
from analysis.patterns import PATTERN_REGISTRY, PatternDetector
from ui.components import card, empty_state, html_table, pct, tone_of
from ui.layout import AppContext
from visuals.charts import ChartFactory


def render(ctx: AppContext) -> None:
    stock, start = ctx.stock, ctx.start
    if len(stock) < 30:
        empty_state("Pattern Lab needs at least 30 days of price history.")
        return
    det = PatternDetector(stock)
    names = list(PATTERN_REGISTRY)

    with card("pl_picker", "Pick a pattern", note="each one is a list comprehension"):
        choice = st.radio("Pattern", names, format_func=lambda n: PATTERN_REGISTRY[n].label,
                          horizontal=True, key="pl_pattern", label_visibility="collapsed")
    info = PATTERN_REGISTRY[choice]

    left, right = st.columns([2.4, 1.6], gap="medium")
    with right:  # controls are created first so their values drive the chart
        with card("pl_params", info.label, note=info.description):
            params = {}
            for spec in info.params:
                params[spec.name] = st.slider(spec.label, spec.min, spec.max, spec.default, spec.step, key=f"pl_{choice}_{spec.name}")
            hits = getattr(det, choice)(**params)
            visible = [h for h in hits if h.index >= start]
            st.markdown(
                f"<span class='pill'>{len(visible)} hits in view</span> &nbsp; <span class='card-note'>{len(hits)} in full history</span>",
                unsafe_allow_html=True,
            )
        with card("pl_code", "The list comprehension", note="live source code"):
            st.code(PatternDetector.get_source(choice), language="python")
        with card("pl_backtest", "Backtest", note="avg return after each hit (full history)"):
            results = backtest(stock.closes(), [h.index for h in hits], config.BACKTEST_HORIZONS)
            rows = [
                [f"+{h} days", str(r.count), (pct(r.avg_return, digits=2), tone_of(r.avg_return or 0)) if r.avg_return is not None else "n/a",
                 pct(r.win_rate, signed=False, digits=0) if r.win_rate is not None else "n/a"]
                for h, r in results.items()
            ]
            st.markdown(html_table(["Horizon", "Signals", "Avg return", "Win rate"], rows), unsafe_allow_html=True)
            mid_res = results.get(10) or next(iter(results.values()), None)
            if mid_res and mid_res.win_rate is not None:
                st.markdown(
                    f"<div class='card-note' style='margin-top:.35rem;font-weight:600;'>"
                    f"Worked {mid_res.win_rate * 100:.0f}% of the time on this data (not a guarantee).</div>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown("<div class='card-note'>Past patterns do not guarantee future results.</div>", unsafe_allow_html=True)
    with left:
        with card("pl_chart"):
            st.pyplot(ChartFactory.pattern_chart(stock, hits, info.label, start))
        with card("pl_summary", "Pattern summary", note="hits in view, default parameters"):
            summary = PatternDetector.summary(det.all_hits(), start)
            half = (len(summary) + 1) // 2
            items = list(summary.items())
            c1, c2 = st.columns(2)
            c1.markdown(html_table(["Pattern", "Hits"], [[k, str(v)] for k, v in items[:half]]), unsafe_allow_html=True)
            c2.markdown(html_table(["Pattern", "Hits"], [[k, str(v)] for k, v in items[half:]]), unsafe_allow_html=True)
