"""Overview tab: KPIs, trend gauge, price chart, volume/RSI/returns/drawdown."""
from __future__ import annotations

import html

import streamlit as st

import config
from analysis.indicators import rsi, sma
from analysis.patterns import PATTERN_REGISTRY, PatternDetector
from models.stock import Stock
from ui.components import card, empty_state, kpi, money, pct, render_overview_skeleton, tone_of
from ui.layout import AppContext
from visuals.charts import ChartFactory


def generate_insight(stock: Stock, start: int, range_key: str) -> tuple[str, str, str]:
    """Build a plain-English summary (chip_label, tone, summary) from Stock metrics."""
    view = stock[start:]
    closes = stock.closes()
    price = stock.latest_price
    fast_vals = [v for v in sma(closes, config.SMA_FAST) if v is not None]
    slow_vals = [v for v in sma(closes, config.SMA_SLOW) if v is not None]
    fast_ma = fast_vals[-1] if fast_vals else price
    slow_ma = slow_vals[-1] if slow_vals else price

    if price > fast_ma and price > slow_ma:
        ma_phrase = "price is above both moving averages"
    elif price < fast_ma and price < slow_ma:
        ma_phrase = "price is below both moving averages"
    else:
        ma_phrase = "price is between its short and long moving averages"

    rsi_vals = [v for v in rsi(closes, config.RSI_PERIOD) if v is not None]
    last_rsi = rsi_vals[-1] if rsi_vals else 50.0
    if last_rsi >= config.RSI_HIGH:
        rsi_phrase = f"RSI is near overbought ({last_rsi:.0f}), so a short pullback is possible"
    elif last_rsi <= config.RSI_LOW:
        rsi_phrase = f"RSI is near oversold ({last_rsi:.0f}), so a bounce is possible"
    else:
        rsi_phrase = f"RSI is neutral ({last_rsi:.0f})"

    ret = view.total_return()
    vol = view.volatility(n=len(view))
    vol_phrase = "low volatility" if vol < 0.18 else ("high volatility" if vol > 0.35 else "moderate volatility")

    label = stock.trend_label()
    score = stock.trend_score()
    tone = "up" if score >= 55 else ("down" if score < 45 else "neutral")
    article = "an" if label.lower()[:1] in ("a", "e", "i", "o", "u") else "a"
    summary = (
        f"{stock.symbol} is in {article} {label.lower()} ({score:.0f}/100): {ma_phrase}; "
        f"{rsi_phrase}. {range_key} return {pct(ret)} with {vol_phrase} ({pct(vol, signed=False)})."
    )
    return label, tone, summary


def risk_level(vol: float, max_dd: float) -> tuple[str, str]:
    """Return (label, tone) for Low / Medium / High risk from volatility and max drawdown."""
    if vol > 0.35 or abs(max_dd) > 0.25:
        return "High risk", "down"
    if vol > 0.20 or abs(max_dd) > 0.12:
        return "Medium risk", "neutral"
    return "Low risk", "up"


def render(ctx: AppContext) -> None:
    stock, start = ctx.stock, ctx.start
    if len(stock) < 5:
        empty_state("Not enough price history to analyse this stock.")
        return

    ov_key = f"{stock.symbol}:{ctx.range_key}"
    skel_slot = st.empty()
    if st.session_state.get("_ov_last_key") != ov_key:
        skel_slot.markdown(render_overview_skeleton(), unsafe_allow_html=True)
        st.session_state["_ov_last_key"] = ov_key
        skel_slot.empty()
    view = stock[start:]
    sign = config.currency_symbol(stock.symbol)
    score, label = stock.trend_score(), stock.trend_label()
    breakdown = stock.trend_breakdown()
    learn_mode = st.toggle("Learn mode", False, key="learn_mode", help="Show plain-English explanations for KPIs, charts, and patterns")

    left, right = st.columns([3, 1.25], gap="medium")
    with left:
        r1, r2 = st.columns(3), st.columns(3)
        with r1[0]:
            kpi("Latest price", money(stock.latest_price, sign), f"{pct(stock.change_1d, digits=2)} today", tone_of(stock.change_1d), accent=True)
        with r1[1]:
            ret = view.total_return()
            kpi(f"Return ({ctx.range_key})", pct(ret), f"{view.dates()[0]} to {view.dates()[-1]}", tone_of(ret))
        with r1[2]:
            kpi("Volatility (ann.)", pct(view.volatility(n=len(view)), signed=False), "std-dev of daily returns")
        with r2[0]:
            kpi("Max drawdown", pct(view.max_drawdown()), "peak to trough", "down")
        with r2[1]:
            kpi("52-week high", money(stock.high_52w, sign), f"{pct(stock.latest_price / stock.high_52w - 1)} from high")
        with r2[2]:
            kpi("52-week low", money(stock.low_52w, sign), f"{pct(stock.latest_price / stock.low_52w - 1)} above low")
        chip_label, chip_tone, insight_text = generate_insight(stock, start, ctx.range_key)
        r_label, r_tone = risk_level(view.volatility(n=len(view)), view.max_drawdown())
        st.markdown(
            f"<div class='insight-card' style='--i:6'>"
            f"<div class='insight-head'><span class='insight-title'>Insight</span>"
            f"<span style='display:flex;gap:.35rem;'>"
            f"<span class='insight-chip {r_tone}'>{html.escape(r_label)}</span>"
            f"<span class='insight-chip {chip_tone}'>{html.escape(chip_label)}</span></span></div>"
            f"<div class='insight-body'>{html.escape(insight_text)}</div></div>",
            unsafe_allow_html=True,
        )
    with right:
        with card("ov_gauge", "Trend Score"):
            st.pyplot(ChartFactory.gauge(score, label))
            bars_spec = [
                ("MA position", breakdown["trend"], 40, "Price vs SMA 20 & SMA 50"),
                ("RSI", breakdown["rsi"], 20, "Momentum balance (30–70 ideal)"),
                ("Momentum", breakdown["momentum"], 25, "Recent return strength"),
                ("Volatility", breakdown["volatility"], 15, "Price stability (lower is calmer)"),
            ]
            bars_html = "".join(
                f"<div class='score-bar-row'>"
                f"<div class='score-bar-head'><span>{lbl}</span><span>{val:.0f}/{mx}</span></div>"
                f"<div class='score-bar-track'><div class='score-bar-fill' style='width:{min(100, max(0, val / mx * 100)):.0f}%'></div></div>"
                f"<div class='score-bar-meaning'>{meaning}</div></div>"
                for lbl, val, mx, meaning in bars_spec
            )
            st.markdown(
                f"<div class='score-bars'>{bars_html}</div>"
                "<div class='card-note' style='margin-top:.35rem;opacity:.8'>(score uses full price history)</div>",
                unsafe_allow_html=True,
            )

    main, side = st.columns([2.6, 1], gap="medium")
    with main:
        with card("ov_price", f"{stock.name} ({stock.symbol})"):
            t = st.columns([1, 1, 1, 1, 2])
            fast = t[0].toggle(f"SMA {config.SMA_FAST}", True, key="ov_sma_fast")
            slow = t[1].toggle(f"SMA {config.SMA_SLOW}", True, key="ov_sma_slow")
            crosses = t[2].toggle("Crosses", True, key="ov_cross", help="Mark golden / death crosses")
            candles = t[3].toggle("Candles", False, key="ov_candles")
            hits = []
            if crosses:
                det = PatternDetector(stock)
                hits = det.golden_cross() + det.death_cross()
            hl_date = st.session_state.get("ov_highlight_date")
            st.pyplot(ChartFactory.price_ma(stock, start, fast, slow, hits, candles, title=" ", highlight_date=hl_date))
    with side:
        with card("ov_patterns", "Latest pattern hits"):
            latest = PatternDetector(stock).latest_hits(limit=6, min_index=start)
            if not latest:
                st.markdown("<div class='card-note'>No patterns fired in this range.</div>", unsafe_allow_html=True)
            else:
                rows_html = "".join(
                    f"<div class='hit-row' style='--i:{idx}'><span class='hit-dot'></span><span class='hit-name'>{html.escape(PATTERN_REGISTRY[h.pattern].label)}</span>"
                    f"<span class='hit-meta'>{h.date:%d %b %y}<br>{sign}{h.price:,.2f}</span>"
                    f"<div class='hit-meaning'>{html.escape(PATTERN_REGISTRY[h.pattern].description)}</div></div>"
                    for idx, h in enumerate(latest) if h.pattern in PATTERN_REGISTRY
                )
                st.markdown(f"<div class='hit-list'>{rows_html}</div>", unsafe_allow_html=True)
                hl_options = [None] + [h.date for h in latest]
                st.selectbox(
                    "Highlight date on chart",
                    hl_options,
                    format_func=lambda d: "None" if d is None else f"{d:%d %b %Y}",
                    key="ov_highlight_date",
                )

    a, b = st.columns(2, gap="medium")
    with a:
        with card("ov_volume"):
            st.pyplot(ChartFactory.volume(stock, start))
            if learn_mode:
                st.markdown("<div class='learn-tip'><b>Volume:</b> Yellow bars mark unusual volume spikes, often accompanying breakouts or reversals.</div>", unsafe_allow_html=True)
    with b:
        with card("ov_rsi"):
            st.pyplot(ChartFactory.rsi_panel(stock, start))
            if learn_mode:
                st.markdown("<div class='learn-tip'><b>What is RSI?</b> Relative Strength Index (0–100). Above 70 suggests overbought; below 30 suggests oversold.</div>", unsafe_allow_html=True)
    c, d = st.columns(2, gap="medium")
    with c:
        with card("ov_hist"):
            st.pyplot(ChartFactory.returns_hist(stock, start))
            if learn_mode:
                st.markdown("<div class='learn-tip'><b>Daily Returns:</b> Shows how often the stock had small vs. large daily gains or losses.</div>", unsafe_allow_html=True)
    with d:
        with card("ov_dd"):
            st.pyplot(ChartFactory.drawdown(stock, start))
            if learn_mode:
                st.markdown("<div class='learn-tip'><b>How to read drawdown:</b> Shows the percentage drop from the previous peak—closer to 0% means near highs.</div>", unsafe_allow_html=True)

    if learn_mode:
        with st.expander("Glossary of Terms", expanded=False):
            st.markdown(
                "- **SMA 20 / SMA 50**: Simple Moving Averages over 20 and 50 trading days.\n"
                "- **Golden Cross**: SMA 20 crosses above SMA 50 (bullish signal).\n"
                "- **Death Cross**: SMA 20 crosses below SMA 50 (bearish signal).\n"
                "- **RSI (14)**: Momentum oscillator; >70 overbought, <30 oversold.\n"
                "- **Max Drawdown**: Largest peak-to-trough decline in the selected range.\n"
                "- **Volatility (ann.)**: Annualized standard deviation of daily returns.\n"
                "- **Trend Score (0–100)**: Composite of MA position (40), RSI (20), Momentum (25), Volatility (15)."
            )
