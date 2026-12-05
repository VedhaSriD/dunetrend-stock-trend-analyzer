"""End-to-end smoke tests of the Streamlit app (no browser needed)."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from analysis.patterns import PATTERN_REGISTRY  # noqa: E402


APP = Path(__file__).resolve().parents[1] / "app.py"


def fresh(launched=True) -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=120)
    at.session_state["launched"] = launched
    return at.run()


def test_launch_screen_then_dashboard():
    at = fresh(launched=False)
    assert not at.exception
    assert at.button(key="open_dash") is not None
    at.button(key="open_dash").click().run()
    assert not at.exception and len(at.tabs) == 5
    assert [t.label for t in at.tabs] == ["Overview", "Pattern Lab", "Portfolio", "Compare", "Report"]


def test_every_range_and_symbol():
    at = fresh()
    for rng in ("1M", "3M", "6M", "1Y", "MAX"):
        at.radio(key="range").set_value(rng).run()
        assert not at.exception, rng
    for sym in ("MSFT", "TSLA", "TCS.NS", "RELIANCE.NS", "INFY.NS"):
        at.selectbox(key="sym_pick").set_value(sym).run()
        assert not at.exception, sym


def test_every_pattern_in_pattern_lab():
    at = fresh()
    for name in PATTERN_REGISTRY:
        at.radio(key="pl_pattern").set_value(name).run()
        assert not at.exception, name


def test_unknown_ticker_shows_error_not_crash():
    at = fresh()
    at.text_input(key="sym_search").set_value("ZZZZNOTREAL").run()
    assert not at.exception
    assert any("Could not load" in e.value for e in at.error)


def test_portfolio_flow():
    at = fresh()
    at.button(key="pf_demo").click().run()
    assert not at.exception
    at.selectbox(key="pf_remove_sel").set_value("MSFT").run()
    at.button(key="pf_remove_btn").click().run()
    assert not at.exception
    at.button(key="pf_clear").click().run()
    assert not at.exception


def test_compare_and_report_tabs():
    at = fresh()
    at.multiselect(key="cp_picks").set_value(["AAPL", "MSFT", "TCS.NS", "INFY.NS", "TSLA"]).run()
    assert not at.exception
    at.multiselect(key="cp_picks").set_value(["AAPL"]).run()
    assert not at.exception
