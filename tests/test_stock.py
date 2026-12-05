import datetime as dt

import pytest

from models.stock import Stock, align_closes
from services.exceptions import DataError


def test_basic_properties(make):
    s = make([100, 110, 121])
    assert len(s) == 3
    assert s.latest_price == 121
    assert s.total_return() == pytest.approx(0.21)
    assert s.change_1d == pytest.approx(0.1)
    assert "TEST" in repr(s)
    assert s[0].close == 100


def test_daily_returns_first_is_zero(make):
    assert make([100, 110, 99]).daily_returns() == pytest.approx([0.0, 0.1, -0.1])


def test_indexing_slice_and_iter(make):
    s = make([1.0, 2.0, 3.0, 4.0])
    assert isinstance(s[1:3], Stock) and len(s[1:3]) == 2
    assert [p.close for p in s] == [1.0, 2.0, 3.0, 4.0]


def test_lt_compares_total_return(make):
    winner, loser = make([100, 150], symbol="WIN"), make([100, 90], symbol="LOSE")
    assert loser < winner
    assert [x.symbol for x in sorted([winner, loser])] == ["LOSE", "WIN"]


def test_max_drawdown(make):
    assert make([100, 120, 90, 130]).max_drawdown() == pytest.approx(-0.25)


def test_slice_by_date_and_tail(make):
    s = make([1.0, 2.0, 3.0, 4.0, 5.0])
    sub = s.slice(dt.date(2024, 1, 2), dt.date(2024, 1, 4))
    assert sub.closes() == [2.0, 3.0, 4.0]
    assert s.tail(2).closes() == [4.0, 5.0]
    assert len(s.tail(None)) == 5
    with pytest.raises(DataError):
        s.slice(dt.date(2030, 1, 1), None)


def test_52w_properties(make):
    s = make([float(x) for x in range(1, 301)])
    assert s.high_52w == 300 and s.low_52w == 49


def test_volatility_zero_for_constant(make):
    assert make([10.0] * 30).volatility() == 0.0


def test_trend_score_bounds_and_labels(make):
    up = make([100 + i for i in range(120)])
    down = make([220 - i for i in range(120)])
    assert 0 <= down.trend_score() < up.trend_score() <= 100
    assert up.trend_label() in {"Uptrend", "Strong Uptrend"}
    assert down.trend_label() in {"Downtrend", "Strong Downtrend"}


def test_empty_stock_raises():
    with pytest.raises(DataError):
        Stock("X", None, [])


def test_from_csv_roundtrip(tmp_path):
    p = tmp_path / "ABC.csv"
    p.write_text("Date,Open,High,Low,Close,Volume\n2024-01-02,10,11,9,10.5,100\n2024-01-03,10.5,12,10,11.5,150\n")
    s = Stock.from_csv(p)
    assert s.symbol == "ABC" and len(s) == 2 and s.latest_price == 11.5


def test_align_closes(make):
    a = make([1, 2, 3, 4], symbol="A")
    b = make([5, 6, 7], symbol="B")
    dates, series = align_closes([a, b])
    assert len(dates) == 3 and series["A"] == [1, 2, 3] and series["B"] == [5, 6, 7]
    assert align_closes([a, b], last_n=2)[1]["A"] == [2, 3]
