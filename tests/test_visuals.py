import io

import pytest
from matplotlib.figure import Figure

from analysis.patterns import PatternDetector
from reports.exporter import ReportExporter
from services.data_provider import CSVProvider
from visuals.charts import ChartFactory


@pytest.fixture(scope="module")
def stocks():
    p = CSVProvider()
    return [p.get(s) for s in ("AAPL", "MSFT", "TSLA")]


def test_every_chart_renders(stocks):
    s = stocks[0]
    hits = PatternDetector(s).golden_cross()
    figs = [
        ChartFactory.price_ma(s, 500, hits=hits),
        ChartFactory.price_ma(s, 700, candles=True),
        ChartFactory.price_ma(s, 0, show_fast=False, show_slow=False),
        ChartFactory.pattern_chart(s, hits, "Golden cross", 300),
        ChartFactory.volume(s, 500),
        ChartFactory.rsi_panel(s, 500),
        ChartFactory.returns_hist(s, 500),
        ChartFactory.drawdown(s, 500),
        ChartFactory.gauge(s.trend_score(), s.trend_label()),
        ChartFactory.allocation_donut({"A": 0.6, "B": 0.4}, "x"),
        ChartFactory.compare(stocks, 252),
        ChartFactory.correlation_heatmap(["A", "B"], [[1, 0.3], [0.3, 1]]),
        ChartFactory.value_history(s.dates()[-30:], s.closes()[-30:], 100.0),
        ChartFactory.empty("nothing here"),
    ]
    for fig in figs:
        assert isinstance(fig, Figure)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=60)
        assert buf.getvalue().startswith(b"\x89PNG")


def test_short_windows_do_not_crash(stocks):
    s = stocks[0]
    start = len(s) - 5  # 5 bars: SMAs are all None
    for fig in (ChartFactory.price_ma(s, start), ChartFactory.rsi_panel(s, start), ChartFactory.returns_hist(s, start),
                ChartFactory.drawdown(s, start), ChartFactory.volume(s, start)):
        fig.savefig(io.BytesIO(), format="png", dpi=50)


def test_heatmap_and_compare_empty_states(stocks):
    assert isinstance(ChartFactory.correlation_heatmap(["A"], [[1.0]]), Figure)
    assert isinstance(ChartFactory.compare(stocks[:1], 5), Figure)


def test_report_exports(stocks, tmp_path):
    r = ReportExporter(stocks[0], 500, "1Y")
    assert r.to_bytes("png").startswith(b"\x89PNG")
    assert r.to_bytes("pdf").startswith(b"%PDF")
    out = r.save(tmp_path / "x" / "report.png")
    assert out.exists() and out.stat().st_size > 1000
    with pytest.raises(ValueError):
        r.to_bytes("gif")
