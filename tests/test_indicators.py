import math
import random

import pandas as pd
import pytest

from analysis import indicators as ind


def test_sma_known_values():
    assert ind.sma([1, 2, 3, 4, 5], 3) == [None, None, 2, 3, 4]


def test_sma_matches_pandas():
    random.seed(1)
    vals = [random.uniform(50, 150) for _ in range(120)]
    expected = pd.Series(vals).rolling(20).mean().tolist()
    got = ind.sma(vals, 20)
    for g, e in zip(got, expected):
        if math.isnan(e):
            assert g is None
        else:
            assert g == pytest.approx(e)


def test_sma_window_longer_than_data():
    assert ind.sma([1, 2], 5) == [None, None]


def test_ema_hand_calculated():
    # alpha = 0.5, seed = SMA(1,2,3) = 2 -> 3 -> 4 -> 5
    assert ind.ema([1, 2, 3, 4, 5, 6], 3) == [None, None, 2, 3, 4, 5]


def test_ema_constant_series():
    assert ind.ema([7.0] * 10, 4)[3:] == [7.0] * 7


def _reference_rsi(values, n):
    """Independent loop implementation of Wilder's RSI."""
    deltas = [values[i] - values[i - 1] for i in range(1, len(values))]
    gain = sum(max(d, 0) for d in deltas[:n]) / n
    loss = sum(max(-d, 0) for d in deltas[:n]) / n
    out = [None] * n
    out.append(100 if loss == 0 else 100 - 100 / (1 + gain / loss))
    for d in deltas[n:]:
        gain = (gain * (n - 1) + max(d, 0)) / n
        loss = (loss * (n - 1) + max(-d, 0)) / n
        out.append(100 if loss == 0 else 100 - 100 / (1 + gain / loss))
    return out


def test_rsi_matches_reference():
    random.seed(3)
    vals = [100.0]
    for _ in range(80):
        vals.append(vals[-1] * (1 + random.uniform(-0.03, 0.03)))
    got, ref = ind.rsi(vals, 14), _reference_rsi(vals, 14)
    assert len(got) == len(vals)
    for g, r in zip(got, ref):
        assert (g is None and r is None) or g == pytest.approx(r)


def test_rsi_extremes():
    assert ind.rsi(list(range(1, 30)), 14)[-1] == 100
    assert ind.rsi(list(range(30, 1, -1)), 14)[-1] == 0
    assert ind.rsi([5.0] * 30, 14)[-1] == 50
    assert all(v is None for v in ind.rsi([1, 2, 3], 14))


def test_daily_returns_alignment():
    assert ind.daily_returns([100, 110, 99]) == pytest.approx([0.0, 0.1, -0.1])


def test_drawdown_series():
    assert ind.drawdown_series([100, 120, 90, 130]) == pytest.approx([0, 0, -0.25, 0])


def test_pearson():
    assert ind.pearson([1, 2, 3], [2, 4, 6]) == pytest.approx(1.0)
    assert ind.pearson([1, 2, 3], [6, 4, 2]) == pytest.approx(-1.0)
    assert ind.pearson([1, 1, 1], [1, 2, 3]) == 0.0
    with pytest.raises(ValueError):
        ind.pearson([1, 2], [1])


def test_window_matrix_and_rolling_vol():
    assert ind.window_matrix([1, 2, 3, 4], 2) == [[1, 2], [2, 3], [3, 4]]
    assert ind.window_matrix([1], 3) == []
    vol = ind.rolling_volatility([0.01, -0.01, 0.02, 0.0, 0.01], 3, annualize=False)
    assert vol[:2] == [None, None] and len(vol) == 5
    assert vol[2] == pytest.approx(ind.stdev([0.01, -0.01, 0.02]))
