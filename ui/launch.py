"""Launch screen: contour background, logo, tagline, animated line, CTA."""
from __future__ import annotations

import html
import math

import streamlit as st

import config
from ui.layout import logo_uri


def _open_dashboard() -> None:
    st.session_state["launched"] = True


def _mini_line() -> str:
    """Decorative animated price line (SVG path)."""
    pts = [(i * 5.6, 45 - 20 * math.sin(i / 7.0) - 9 * math.sin(i / 2.7 + 1) - i * 0.12) for i in range(101)]
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    last_x, last_y = pts[-1]
    return (
        "<svg viewBox='0 0 560 90' preserveAspectRatio='none'>"
        f"<polyline class='line' fill='none' stroke='#5E6B2F' stroke-width='3' stroke-linecap='round' stroke-linejoin='round' points='{path}'/>"
        f"<circle cx='{last_x:.1f}' cy='{last_y:.1f}' r='6' fill='#FFC400' stroke='#434D20' stroke-width='2'/></svg>"
    )


def render_launch() -> None:
    """Draw the full-screen launch page."""
    chips = ["11 list-comprehension pattern detectors", "Trend Score 0-100 + backtest", "Portfolio what-if & compare"]
    st.markdown(
        "<div class='launch-bg'></div><div class='launch'>"
        f"<img class='logo' src='{logo_uri()}' alt='logo'/>"
        f"<h1>{config.APP_NAME}</h1><p class='tag'>{html.escape(config.TAGLINE)} Stock trend analysis with Python, OOP and Matplotlib.</p>"
        f"{_mini_line()}"
        f"<div class='chips'>{''.join(f'<span class=chip>{html.escape(c)}</span>' for c in chips)}</div></div>",
        unsafe_allow_html=True,
    )
    _, mid, _ = st.columns([1, 1, 1])
    with mid:
        st.button("Open Dashboard", type="primary", width="stretch", key="open_dash", on_click=_open_dashboard)
    st.markdown(f"<div class='disclaimer'>{html.escape(config.DISCLAIMER)}</div>", unsafe_allow_html=True)
