"""Small reusable UI building blocks (cards, KPIs, tables, formatting)."""
from __future__ import annotations

import html
from contextlib import contextmanager
from typing import Iterator, Sequence

import streamlit as st


def pct(x: float | None, signed: bool = True, digits: int = 1) -> str:
    """Format a fraction as a percentage string."""
    if x is None:
        return "n/a"
    return f"{x:+.{digits}%}" if signed else f"{x:.{digits}%}"


def money(x: float, sign: str = "$") -> str:
    return f"{sign}{x:,.2f}"


def tone_of(x: float) -> str:
    """CSS tone class for a signed number."""
    return "up" if x > 0 else "down" if x < 0 else ""


@contextmanager
def card(key: str, title: str | None = None, note: str | None = None) -> Iterator[None]:
    """A bento-grid card: styled keyed container with an optional title."""
    with st.container(key=f"card_{key}"):
        if title:
            extra = f" <span class='card-note'>{html.escape(note)}</span>" if note else ""
            st.markdown(f"<div class='card-title'>{html.escape(title)}{extra}</div>", unsafe_allow_html=True)
        yield


def kpi(label: str, value: str, sub: str = "", tone: str = "", accent: bool = False) -> None:
    """Render a KPI card."""
    cls = "kpi accent" if accent else "kpi"
    sub_html = f"<div class='kpi-sub {tone}'>{html.escape(sub)}</div>" if sub else ""
    st.markdown(
        f"<div class='{cls}'><div class='kpi-label'>{html.escape(label)}</div>"
        f"<div class='kpi-value'>{html.escape(value)}</div>{sub_html}</div>",
        unsafe_allow_html=True,
    )


def html_table(headers: Sequence[str], rows: Sequence[Sequence[object]], right_from: int = 1) -> str:
    """Build an HTML table. A cell may be ``(text, tone_class)``; columns from ``right_from`` are right-aligned."""
    head = "".join(f"<th class='{'r' if i >= right_from else ''}'>{html.escape(h)}</th>" for i, h in enumerate(headers))
    body = []
    for row in rows:
        cells = []
        for i, cell in enumerate(row):
            text, tone = cell if isinstance(cell, tuple) else (cell, "")
            classes = " ".join(c for c in ("r" if i >= right_from else "", tone) if c)
            cells.append(f"<td class='{classes}'>{html.escape(str(text))}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return f"<table class='dt'><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def empty_state(message: str, retry_key: str | None = None) -> bool:
    """Render a friendly empty/error state with an optional retry button."""
    st.markdown(
        "<div class='empty state-panel'>"
        "<div style='font-size:1.6rem;margin-bottom:.35rem;'>&#127964;</div>"
        f"<div>{html.escape(message)}</div></div>",
        unsafe_allow_html=True,
    )
    if retry_key:
        return st.button("Retry", key=retry_key)
    return False


def render_overview_skeleton() -> str:
    """Return HTML for shimmering overview skeleton cards."""
    kpis = "".join("<div class='skeleton-box skeleton-kpi'></div>" for _ in range(3))
    rows = "".join("<div class='skeleton-box skeleton-row'></div>" for _ in range(6))
    return (
        "<div style='display:grid;grid-template-columns:2.4fr 1fr;gap:1rem;margin-bottom:.8rem;'>"
        f"<div><div style='display:grid;grid-template-columns:repeat(3,1fr);gap:.7rem;'>{kpis}</div>"
        f"<div style='display:grid;grid-template-columns:repeat(3,1fr);gap:.7rem;'>{kpis}</div></div>"
        "<div class='skeleton-box skeleton-gauge'></div></div>"
        "<div style='display:grid;grid-template-columns:2.6fr 1fr;gap:1rem;'>"
        "<div class='skeleton-box skeleton-chart'></div>"
        f"<div>{rows}</div></div>"
    )


def notice(message: str) -> None:
    st.markdown(f"<div class='notice'>{html.escape(message)}</div>", unsafe_allow_html=True)
