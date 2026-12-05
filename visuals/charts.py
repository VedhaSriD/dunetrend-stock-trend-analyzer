"""ChartFactory: every Matplotlib figure used by DuneTrend.

Each chart exists in two forms:
* ``draw_*``  - draws onto an existing Axes (used by the report exporter)
* the plain method (``price_ma`` etc.) - returns a ready-made ``Figure``

Figures are created with ``matplotlib.figure.Figure`` (not pyplot) so nothing
leaks in a long-running Streamlit server.
"""
from __future__ import annotations

import datetime as dt
import math
from typing import Sequence

import matplotlib.dates as mdates
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Circle, Rectangle, Wedge
from matplotlib.ticker import FuncFormatter, PercentFormatter

import config
from analysis.indicators import drawdown_series, rsi, sma
from analysis.patterns import PatternDetector, PatternHit
from models.stock import Stock, align_closes
from visuals.theme import C, HEAT_CMAP, LINE_COLORS, MONO, apply_theme, shades, style_axes

apply_theme()

FIG_W = 10.0


def _fig(height: float = 4.5, width: float = FIG_W) -> tuple[Figure, Axes]:
    fig = Figure(figsize=(width, height), dpi=110, facecolor=C.sand_card, layout="constrained")
    ax = fig.subplots()
    style_axes(ax)
    return fig, ax


def _x(dates: Sequence[dt.date]) -> list[float]:
    return [float(v) for v in mdates.date2num(list(dates))]


def _date_axis(ax: Axes) -> None:
    ax.xaxis_date()
    loc = mdates.AutoDateLocator(minticks=4, maxticks=8)
    ax.xaxis.set_major_locator(loc)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))


def _label_last(ax: Axes, x: float, y: float, text: str) -> None:
    ax.annotate(
        text,
        xy=(x, y),
        xytext=(8, 0),
        textcoords="offset points",
        va="center",
        fontsize=8,
        fontfamily=MONO,
        color=C.text,
        bbox=dict(boxstyle="round,pad=0.3", fc=C.yellow, ec=C.olive_dark, lw=0.6),
        annotation_clip=False,
        zorder=6,
    )


def _pad_right(ax: Axes, x: Sequence[float], frac: float = 0.07) -> None:
    span = (x[-1] - x[0]) or 1.0
    ax.set_xlim(x[0] - span * 0.01, x[-1] + span * frac)


class ChartFactory:
    """Static methods that build themed Matplotlib charts."""

    # ------------------------------------------------------------------ price
    @staticmethod
    def draw_price(
        ax: Axes,
        stock: Stock,
        start: int = 0,
        show_fast: bool = True,
        show_slow: bool = True,
        hits: Sequence[PatternHit] | None = None,
        candles: bool = False,
        title: str | None = "Price & moving averages",
        highlight_date: dt.date | None = None,
    ) -> None:
        closes = stock.closes()
        x = _x(stock.dates()[start:])
        y = closes[start:]
        visible_vals: list[float] = []
        if candles:
            opens, highs, lows = stock.opens()[start:], stock.highs()[start:], stock.lows()[start:]
            lo_c, hi_c = min(lows), max(highs)
            visible_vals.extend(lows)
            visible_vals.extend(highs)
            for xi, o, h, l, c in zip(x, opens, highs, lows, y):
                color = C.olive if c >= o else C.umber
                ax.vlines(xi, l, h, color=color, linewidth=0.8, zorder=2)
                ax.add_patch(Rectangle((xi - 0.3, min(o, c)), 0.6, max(abs(c - o), (hi_c - lo_c) * 0.002), color=color, zorder=3))
        else:
            visible_vals.extend(y)

        sma_series: list[tuple[list[tuple[float, float]], str, str]] = []
        for flag, n, color, label in (
            (show_fast, config.SMA_FAST, C.olive_dark, f"SMA {config.SMA_FAST}"),
            (show_slow, config.SMA_SLOW, C.umber, f"SMA {config.SMA_SLOW}"),
        ):
            if not flag:
                continue
            pts = [(xi, v) for xi, v in zip(x, sma(closes, n)[start:]) if v is not None]
            if pts:
                sma_series.append((pts, color, label))
                visible_vals.extend(v for _, v in pts)

        lo, hi = min(visible_vals), max(visible_vals)
        pad = (hi - lo) * 0.02 or hi * 0.02
        floor = lo - pad
        if not candles:
            ax.fill_between(x, floor, y, color=C.olive, alpha=0.10, linewidth=0, zorder=1)
            ax.plot(x, y, color=C.olive, lw=1.8, label="Close", zorder=3)
        ax.set_ylim(floor, hi + pad * 1.15)

        for pts, color, label in sma_series:
            ax.plot(*zip(*pts), color=color, lw=1.2, label=label, zorder=4)

        if hits:
            hx = [_x([stock.dates()[h.index]])[0] for h in hits if h.index >= start]
            hy = [h.price for h in hits if h.index >= start]
            if hx:
                ax.scatter(hx, hy, marker="^", s=70, color=C.yellow, edgecolor=C.olive_dark, linewidth=1.0, zorder=7, label="Pattern hit")

        if highlight_date is not None:
            dates_view = stock.dates()[start:]
            for idx_d, d_val in enumerate(dates_view):
                if d_val == highlight_date:
                    hx_sel = x[idx_d]
                    hy_sel = y[idx_d]
                    ax.axvline(hx_sel, color=C.yellow, lw=1.6, linestyle="--", zorder=6)
                    ax.scatter([hx_sel], [hy_sel], marker="o", s=110, color=C.yellow, edgecolor=C.olive_dark, linewidth=1.4, zorder=8)
                    break

        _label_last(ax, x[-1], y[-1], f"{y[-1]:,.2f}")
        _pad_right(ax, x)
        _date_axis(ax)
        if title:
            ax.set_title(title)
        ax.legend(loc="upper left", ncols=4)

    @staticmethod
    def price_ma(stock: Stock, start: int = 0, show_fast: bool = True, show_slow: bool = True,
                 hits: Sequence[PatternHit] | None = None, candles: bool = False,
                 title: str | None = None, highlight_date: dt.date | None = None) -> Figure:
        fig, ax = _fig(4.5)
        ChartFactory.draw_price(ax, stock, start, show_fast, show_slow, hits, candles,
                                title or f"{stock.symbol}  price & moving averages", highlight_date=highlight_date)
        return fig

    @staticmethod
    def pattern_chart(stock: Stock, hits: Sequence[PatternHit], label: str, start: int = 0) -> Figure:
        fig, ax = _fig(4.5)
        ChartFactory.draw_price(ax, stock, start, True, True, hits, False, f"{label} - {len([h for h in hits if h.index >= start])} hits in view")
        return fig

    # ----------------------------------------------------------------- volume
    @staticmethod
    def draw_volume(ax: Axes, stock: Stock, start: int = 0) -> None:
        vols = stock.volumes()
        spikes = {h.index for h in PatternDetector(stock).volume_spike()}
        x = _x(stock.dates()[start:])
        colors = [C.yellow if (start + k) in spikes else C.olive_light for k in range(len(x))]
        ax.bar(x, vols[start:], width=0.9, color=colors, edgecolor="none", linewidth=0)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1e6:.0f}M" if v >= 1e6 else f"{v / 1e3:.0f}K"))
        _pad_right(ax, x, 0.01)
        _date_axis(ax)
        ax.set_title("Volume (spikes in yellow)")

    @staticmethod
    def volume(stock: Stock, start: int = 0) -> Figure:
        fig, ax = _fig(2.8)
        ChartFactory.draw_volume(ax, stock, start)
        return fig

    # -------------------------------------------------------------------- RSI
    @staticmethod
    def draw_rsi(ax: Axes, stock: Stock, start: int = 0) -> None:
        vals = rsi(stock.closes(), config.RSI_PERIOD)[start:]
        x = _x(stock.dates()[start:])
        pts = [(xi, v) for xi, v in zip(x, vals) if v is not None]
        ax.axhspan(config.RSI_HIGH, 100, color=C.umber, alpha=0.15, linewidth=0)
        ax.axhspan(0, config.RSI_LOW, color=C.olive_light, alpha=0.25, linewidth=0)
        for level in (config.RSI_LOW, config.RSI_HIGH):
            ax.axhline(level, color=C.olive_dark, lw=0.8, linestyle=":")
        if pts:
            ax.plot(*zip(*pts), color=C.olive_dark, lw=1.4)
        ax.set_ylim(0, 100)
        ax.set_yticks([0, 30, 50, 70, 100])
        _pad_right(ax, x, 0.01)
        _date_axis(ax)
        ax.set_title(f"RSI ({config.RSI_PERIOD})")

    @staticmethod
    def rsi_panel(stock: Stock, start: int = 0) -> Figure:
        fig, ax = _fig(2.8)
        ChartFactory.draw_rsi(ax, stock, start)
        return fig

    # -------------------------------------------------------------- histogram
    @staticmethod
    def draw_returns_hist(ax: Axes, stock: Stock, start: int = 0) -> None:
        rets = stock.daily_returns()[max(start, 1):]
        if len(rets) < 2:
            ax.text(0.5, 0.5, "Not enough data", ha="center", va="center", transform=ax.transAxes)
            return
        _, _, patches = ax.hist(rets, bins=min(30, max(5, len(rets) // 3)), color=C.olive_light, edgecolor=C.sand_card)
        for p in patches:
            if p.get_x() + p.get_width() / 2 < 0:
                p.set_facecolor(C.umber)
        mean = sum(rets) / len(rets)
        ax.axvline(mean, color=C.olive_dark, lw=1.5, linestyle="--", label=f"mean {mean:+.2%}")
        ax.xaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=1))
        ax.set_title("Daily returns distribution")
        ax.legend(loc="upper right")

    @staticmethod
    def returns_hist(stock: Stock, start: int = 0) -> Figure:
        fig, ax = _fig(2.8)
        ChartFactory.draw_returns_hist(ax, stock, start)
        return fig

    # --------------------------------------------------------------- drawdown
    @staticmethod
    def draw_drawdown(ax: Axes, stock: Stock, start: int = 0) -> None:
        dd = drawdown_series(stock.closes()[start:])
        x = _x(stock.dates()[start:])
        ax.fill_between(x, dd, 0, color=C.umber, alpha=0.45, linewidth=0)
        ax.plot(x, dd, color=C.umber, lw=1.2)
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
        ax.set_ylim(min(dd) * 1.15 - 0.005, 0.01)
        _pad_right(ax, x, 0.01)
        _date_axis(ax)
        ax.set_title(f"Drawdown (underwater) - max {min(dd):.1%}")

    @staticmethod
    def drawdown(stock: Stock, start: int = 0) -> Figure:
        fig, ax = _fig(2.8)
        ChartFactory.draw_drawdown(ax, stock, start)
        return fig

    # ------------------------------------------------------------------ gauge
    @staticmethod
    def draw_gauge(ax: Axes, score: float, label: str) -> None:
        ax.set_axis_off()
        ax.set_aspect("equal")
        ax.set_xlim(-1.3, 1.3)
        ax.set_ylim(-0.75, 1.15)
        colors = [C.umber, "#A9794F", C.sand_deep, C.olive_light, C.olive_dark]
        for k, color in enumerate(colors):
            ax.add_patch(Wedge((0, 0), 1.0, 180 - 36 * (k + 1), 180 - 36 * k, width=0.28, facecolor=color, edgecolor=C.sand_card, linewidth=2))
        angle = math.radians(180 - max(0.0, min(100.0, score)) * 1.8)
        tip = (0.74 * math.cos(angle), 0.74 * math.sin(angle))
        ax.plot([0, tip[0]], [0, tip[1]], color=C.text, lw=2.6, solid_capstyle="round", zorder=5)
        ax.add_patch(Circle((0, 0), 0.07, color=C.text, zorder=6))
        ax.add_patch(Circle(tip, 0.055, facecolor=C.yellow, edgecolor=C.olive_dark, linewidth=1.0, zorder=7))
        ax.text(0, -0.28, f"{score:.0f}", ha="center", va="center", fontsize=24, fontweight="bold", fontfamily=MONO, color=C.olive_dark)
        ax.text(0, -0.55, label, ha="center", va="center", fontsize=10, fontweight="bold", color=C.text)
        ax.text(-1.0, -0.07, "0", ha="center", va="top", fontsize=8, color=C.text)
        ax.text(1.0, -0.07, "100", ha="center", va="top", fontsize=8, color=C.text)

    @staticmethod
    def gauge(score: float, label: str) -> Figure:
        fig = Figure(figsize=(4.2, 3.0), dpi=110, facecolor=C.sand_card, layout="constrained")
        ChartFactory.draw_gauge(fig.subplots(), score, label)
        return fig

    # ------------------------------------------------------------------ donut
    @staticmethod
    def draw_donut(ax: Axes, labels: Sequence[str], values: Sequence[float], center_text: str = "") -> None:
        ax.grid(False)
        total = sum(values) or 1.0
        wedges, _ = ax.pie(
            values, colors=shades(len(values)), startangle=90, counterclock=False,
            wedgeprops=dict(width=0.38, edgecolor=C.sand_card, linewidth=2),
        )
        ax.legend(wedges, [f"{lbl}  {v / total:.1%}" for lbl, v in zip(labels, values)], loc="center left", bbox_to_anchor=(1.0, 0.5))
        if center_text:
            ax.text(0, 0, center_text, ha="center", va="center", fontsize=11, fontweight="bold", fontfamily=MONO, color=C.olive_dark)
        ax.set_title("Allocation")

    @staticmethod
    def allocation_donut(weights: dict[str, float], center_text: str = "") -> Figure:
        fig, ax = _fig(3.6, 6.0)
        ChartFactory.draw_donut(ax, list(weights), list(weights.values()), center_text)
        return fig

    # ---------------------------------------------------------- value history
    @staticmethod
    def draw_value_history(ax: Axes, dates: Sequence[dt.date], values: Sequence[float], invested: float, sign: str = "$") -> None:
        x = _x(dates)
        ax.fill_between(x, values, min(values) * 0.98, color=C.olive, alpha=0.12, linewidth=0)
        ax.plot(x, values, color=C.olive, lw=1.8, label="Portfolio value (what-if)")
        ax.axhline(invested, color=C.umber, lw=1.1, linestyle="--", label=f"Invested {sign}{invested:,.0f}")
        _label_last(ax, x[-1], values[-1], f"{sign}{values[-1]:,.0f}")
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{sign}{v:,.0f}"))
        _pad_right(ax, x, 0.12)
        _date_axis(ax)
        ax.set_title("Portfolio value over time")
        ax.legend(loc="upper left")

    @staticmethod
    def value_history(dates: Sequence[dt.date], values: Sequence[float], invested: float, sign: str = "$") -> Figure:
        fig, ax = _fig(3.6)
        ChartFactory.draw_value_history(ax, dates, values, invested, sign)
        return fig

    # ---------------------------------------------------------------- compare
    @staticmethod
    def compare(stocks: Sequence[Stock], days: int | None = None) -> Figure:
        dates, series = align_closes(list(stocks), days)
        if len(dates) < 2:
            return ChartFactory.empty("No overlapping dates between the selected stocks")
        fig, ax = _fig(4.5)
        x = _x(dates)
        ax.axhline(100, color=C.olive_dark, lw=0.9, linestyle=":")
        for k, (sym, closes) in enumerate(series.items()):
            norm = [c / closes[0] * 100 for c in closes]
            color = LINE_COLORS[k % len(LINE_COLORS)]
            ax.plot(x, norm, color=color, lw=1.8, label=sym)
            ax.annotate(f"{sym} {norm[-1]:.0f}", xy=(x[-1], norm[-1]), xytext=(6, 0), textcoords="offset points",
                        va="center", fontsize=8, fontfamily=MONO, color=color, annotation_clip=False)
        _pad_right(ax, x, 0.14)
        _date_axis(ax)
        ax.set_title("Normalized performance (base = 100)")
        ax.legend(loc="upper left", ncols=min(len(series), 5))
        return fig

    # ---------------------------------------------------------------- heatmap
    @staticmethod
    def correlation_heatmap(symbols: Sequence[str], matrix: Sequence[Sequence[float]]) -> Figure:
        if len(symbols) < 2:
            return ChartFactory.empty("Add at least two holdings to see correlations")
        size = max(4.2, 0.9 * len(symbols) + 2)
        fig, ax = _fig(size * 0.85, size)
        ax.grid(False)
        im = ax.imshow(np.array(matrix), cmap=HEAT_CMAP, vmin=-1, vmax=1)
        ax.set_xticks(range(len(symbols)), labels=symbols, rotation=30, ha="right")
        ax.set_yticks(range(len(symbols)), labels=symbols)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for i, row in enumerate(matrix):
            for j, v in enumerate(row):
                ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=9, fontfamily=MONO,
                        color=C.sand_card if v > 0.45 else C.text)
        fig.colorbar(im, ax=ax, shrink=0.8)
        ax.set_title("Correlation of daily returns")
        return fig

    # ---------------------------------------------------------------- utility
    @staticmethod
    def empty(message: str, height: float = 3.0) -> Figure:
        """A themed placeholder figure with a centred message."""
        fig, ax = _fig(height)
        ax.set_axis_off()
        ax.text(0.5, 0.5, message, ha="center", va="center", fontsize=11, color=C.olive_dark, transform=ax.transAxes)
        return fig
