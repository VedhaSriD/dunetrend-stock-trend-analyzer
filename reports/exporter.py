"""ReportExporter: one-page PNG/PDF summary of a stock."""
from __future__ import annotations

import io
from pathlib import Path

from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

import config
from analysis.patterns import PatternDetector
from models.stock import Stock
from visuals.charts import ChartFactory
from visuals.theme import C, MONO, style_axes


class ReportExporter:
    """Builds a themed summary page and exports it as PNG or PDF."""

    def __init__(self, stock: Stock, start: int = 0, range_label: str = "MAX") -> None:
        self.stock = stock
        self.start = max(0, min(start, len(stock) - 2))
        self.range_label = range_label

    # ---- figure ------------------------------------------------------------
    def build_figure(self) -> Figure:
        stock, start = self.stock, self.start
        view = stock[start:]
        sign = config.currency_symbol(stock.symbol)
        score, label = stock.trend_score(), stock.trend_label()

        fig = Figure(figsize=(8.5, 11), dpi=150, facecolor=C.sand_card, layout="constrained")
        gs = fig.add_gridspec(6, 2, height_ratios=[0.75, 2.6, 1.3, 1.3, 1.7, 0.2])

        # header
        head = fig.add_subplot(gs[0, :])
        head.set_axis_off()
        head.add_patch(Rectangle((0, 0), 1, 1, transform=head.transAxes, facecolor=C.olive, edgecolor="none"))
        head.text(0.02, 0.78, f"{config.APP_NAME}  |  {stock.symbol}", color=C.sand_card, fontsize=17, fontweight="bold", transform=head.transAxes, va="center")
        head.text(0.02, 0.52, f"{stock.name}   {view.dates()[0]} to {view.dates()[-1]}  ({self.range_label})", color=C.sand, fontsize=9, transform=head.transAxes, va="center")
        stats = [
            ("Latest", f"{sign}{stock.latest_price:,.2f}"),
            ("Period return", f"{view.total_return():+.1%}"),
            ("Volatility", f"{view.volatility(n=len(view)):.1%}"),
            ("Max drawdown", f"{view.max_drawdown():.1%}"),
            ("Trend score", f"{score:.0f}"),
        ]
        for k, (name, value) in enumerate(stats):
            x = 0.02 + k * 0.195
            head.text(x, 0.30, name, color=C.sand, fontsize=7, transform=head.transAxes, va="center")
            head.text(x, 0.13, value, color=C.yellow if name == "Trend score" else C.sand_card, fontsize=10, fontweight="bold", fontfamily=MONO, transform=head.transAxes, va="center")
        head.set_xlim(0, 1)
        head.set_ylim(0, 1)

        det = PatternDetector(stock)
        crosses = det.golden_cross() + det.death_cross()
        ax_price = fig.add_subplot(gs[1, :])
        ChartFactory.draw_price(ax_price, stock, start, hits=crosses, title="Price, moving averages and crosses")
        for rowcol, drawer in (((2, 0), ChartFactory.draw_volume), ((2, 1), ChartFactory.draw_rsi),
                               ((3, 0), ChartFactory.draw_returns_hist), ((3, 1), ChartFactory.draw_drawdown)):
            ax = fig.add_subplot(gs[rowcol])
            style_axes(ax)
            drawer(ax, stock, start)

        ax_g = fig.add_subplot(gs[4, 0])
        ChartFactory.draw_gauge(ax_g, score, label)
        ax_t = fig.add_subplot(gs[4, 1])
        ax_t.set_axis_off()
        counts = {k: v for k, v in PatternDetector.summary(det.all_hits(), start).items() if v}
        ax_t.set_title("Pattern hits in period")
        ax_t.set_xlim(0, 1)
        ax_t.set_ylim(0, 1)
        for k, (name, count) in enumerate(sorted(counts.items(), key=lambda kv: -kv[1])[:9]):
            y = 0.92 - k * 0.105
            ax_t.text(0.02, y, name, fontsize=8.5, va="center", transform=ax_t.transAxes)
            ax_t.text(0.98, y, str(count), fontsize=8.5, va="center", ha="right", fontfamily=MONO, fontweight="bold", transform=ax_t.transAxes)
        if not counts:
            ax_t.text(0.5, 0.5, "No patterns fired", ha="center", va="center", transform=ax_t.transAxes)

        foot = fig.add_subplot(gs[5, :])
        foot.set_axis_off()
        foot.text(0.5, 0.5, config.DISCLAIMER, ha="center", va="center", fontsize=7, color=C.umber, transform=foot.transAxes)
        return fig

    # ---- export ------------------------------------------------------------
    def to_bytes(self, fmt: str = "png") -> bytes:
        """Render the report to ``png`` or ``pdf`` bytes."""
        fmt = fmt.lower()
        if fmt not in {"png", "pdf"}:
            raise ValueError("fmt must be 'png' or 'pdf'")
        buf = io.BytesIO()
        self.build_figure().savefig(buf, format=fmt, dpi=150)
        return buf.getvalue()

    def save(self, path: str | Path) -> Path:
        """Write the report to ``path`` (extension decides the format)."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(self.to_bytes(path.suffix.lstrip(".") or "png"))
        return path
