import pytest

from analysis.backtest import backtest, forward_returns
from analysis.scoring import score_label, trend_score


def test_forward_returns():
    closes = [100, 110, 121, 133.1]
    assert forward_returns(closes, [0, 1], 1) == pytest.approx([0.1, 0.1])
    assert forward_returns(closes, [0, 3], 2) == pytest.approx([0.21])
    assert forward_returns(closes, [3], 1) == []


def test_backtest_stats():
    closes = [100, 110, 99, 120, 90, 100]
    res = backtest(closes, [0, 2], horizons=(1, 3))
    assert res[1].count == 2
    assert res[1].avg_return == pytest.approx((0.1 + (120 / 99 - 1)) / 2)
    assert res[1].win_rate == 1.0
    # horizon 3: 100 -> 120 (+20%) and 99 -> 100 (+1.01%)
    assert res[3].count == 2
    assert res[3].avg_return == pytest.approx((0.2 + (100 / 99 - 1)) / 2)


def test_backtest_without_enough_data():
    res = backtest([100, 101], [0], horizons=(5,))
    assert res[5].count == 0 and res[5].avg_return is None and res[5].win_rate is None


def test_score_labels():
    assert score_label(90) == "Strong Uptrend" and score_label(65) == "Uptrend"
    assert score_label(50) == "Sideways" and score_label(30) == "Downtrend"
    assert score_label(5) == "Strong Downtrend"


def test_trend_score_short_series_is_neutral():
    assert trend_score([100.0]) == 50.0
