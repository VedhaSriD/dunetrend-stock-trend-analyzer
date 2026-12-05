"""Shared layout: CSS injection, state, data loading, top bar, ticker dock."""
from __future__ import annotations

import base64
import html
from dataclasses import dataclass

import streamlit as st

import config
from models.stock import Stock
from services.data_provider import CSVProvider, LoadResult, load_stock
from services.exceptions import DataError


@dataclass
class TopBarState:
    """Values chosen in the top command bar."""

    symbol: str
    range_key: str
    live: bool


@dataclass
class AppContext:
    """Everything a tab needs to render."""

    stock: Stock
    symbol: str
    range_key: str
    live: bool
    start: int  # index of the first visible trading day

    @property
    def days(self) -> int | None:
        return config.RANGES[self.range_key]


def start_index(stock: Stock, range_key: str) -> int:
    """First visible index for a date-range chip (at least 2 bars stay visible)."""
    days = config.RANGES.get(range_key)
    if days is None:
        return 0
    return max(0, min(len(stock) - max(days, 2), len(stock) - 2))


def _read_asset(name: str) -> str:
    return (config.ASSETS_DIR / name).read_text(encoding="utf-8")


def _svg_data_uri(svg: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def logo_uri() -> str:
    return _svg_data_uri(_read_asset("logo.svg"))


def inject_css() -> None:
    """Inject assets/theme.css and assets/motion.css (with the contour background embedded)."""
    css = _read_asset("theme.css").replace("{{CONTOUR}}", _svg_data_uri(_read_asset("contour_bg.svg")))
    motion_path = config.ASSETS_DIR / "motion.css"
    motion_css = motion_path.read_text(encoding="utf-8") if motion_path.exists() else ""
    st.markdown(f"<style>{css}\n{motion_css}</style>", unsafe_allow_html=True)


def inject_motion_js() -> None:
    """Inject assets/motion.js via components.v1.html when ENABLE_MOTION_JS is True."""
    if not getattr(config, "ENABLE_MOTION_JS", True):
        return
    js_path = config.ASSETS_DIR / "motion.js"
    if not js_path.exists():
        return
    js = js_path.read_text(encoding="utf-8")
    st.components.v1.html(f"<script>{js}</script>", height=0, width=0)


@st.cache_resource(ttl=3600, show_spinner=False)
def get_stock(symbol: str, live: bool) -> LoadResult:
    """Cached data loading (cache -> provider -> sample fallback)."""
    return load_stock(symbol, prefer_live=live)


def render_top_bar() -> TopBarState:
    """Olive command bar: logo, ticker search, source toggle and range chips."""
    with st.container(key="topbar"):
        c_logo, c_search, c_live, c_range = st.columns([2.1, 3.2, 1.5, 3.2], vertical_alignment="center")
        with c_logo:
            st.markdown(
                f"<div class='logo-row'><img src='{logo_uri()}' alt='logo'/>"
                f"<div><span>{config.APP_NAME}</span><small>{config.TAGLINE}</small></div></div>",
                unsafe_allow_html=True,
            )
        with c_search:
            a, b = st.columns([1, 1.2])
            pick = a.selectbox("Sample stock", list(config.SAMPLE_SYMBOLS), key="sym_pick", label_visibility="collapsed")
            typed = b.text_input("Search ticker", key="sym_search", placeholder="Search ticker (e.g. NVDA)", label_visibility="collapsed")
        with c_live:
            live = st.toggle("Live data", value=False, key="live", help="Fetch from Yahoo Finance via yfinance (cached). Falls back to sample data.")
        with c_range:
            range_key = st.radio("Range", list(config.RANGES), index=list(config.RANGES).index(config.DEFAULT_RANGE),
                                 horizontal=True, key="range", label_visibility="collapsed")
    symbol = (typed.strip().upper() or pick) if typed is not None else pick
    return TopBarState(symbol, range_key, live)


def _spark_svg(values: list[float], width: int = 64, height: int = 18) -> str:
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1.0
    pts = " ".join(f"{i * width / max(len(values) - 1, 1):.1f},{height - (v - lo) / span * (height - 2) - 1:.1f}" for i, v in enumerate(values))
    return f"<svg width='{width}' height='{height}' viewBox='0 0 {width} {height}'><polyline fill='none' stroke='#C9D68A' stroke-width='1.5' points='{pts}'/></svg>"


@st.cache_resource(show_spinner=False)
def _dock_data() -> list[tuple[str, float, float, list[float]]]:
    provider = CSVProvider()
    rows: list[tuple[str, float, float, list[float]]] = []
    for sym in config.SAMPLE_SYMBOLS:
        try:
            s = provider.get(sym)
        except DataError:
            continue
        rows.append((sym, s.latest_price, s.change_1d, s.closes()[-30:]))
    return rows


def render_ticker_dock() -> None:
    """Bottom watchlist strip with sparklines (like a ticker tape)."""
    items = []
    for sym, last, chg, spark in _dock_data():
        cls = "dock-up" if chg >= 0 else "dock-down"
        arrow = "\u25b2" if chg >= 0 else "\u25bc"
        items.append(
            f"<div class='dock-item'><b>{html.escape(sym)}</b>{_spark_svg(spark)}"
            f"<span>{last:,.2f}</span><span class='{cls}'>{arrow}{abs(chg):.1%}</span></div>"
        )
    st.markdown(
        f"<div class='dock'><div class='dock-items'>{''.join(items)}</div>"
        f"<div class='dock-note'>{html.escape(config.DISCLAIMER)}</div></div>",
        unsafe_allow_html=True,
    )
