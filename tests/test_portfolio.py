import pytest

from models.portfolio import StockPortfolio


@pytest.fixture
def pf(make):
    aaa = make([10, 11, 12], symbol="AAA")
    bbb = make([20, 19, 18], symbol="BBB")
    p = StockPortfolio("Test")
    p.add(aaa, 10, 10)  # cost 100, value 120, +20%
    p.add(bbb, 5, 20)   # cost 100, value 90, -10%
    return p


def test_totals(pf):
    assert pf.invested() == 200
    assert pf.total_value() == 210
    assert pf.pnl() == 10
    assert pf.pnl_pct() == pytest.approx(0.05)


def test_weights_sum_to_one(pf):
    w = pf.weights()
    assert w["AAA"] == pytest.approx(120 / 210) and sum(w.values()) == pytest.approx(1.0)


def test_best_and_worst(pf):
    assert pf.best_performer() == ("AAA", pytest.approx(0.2))
    assert pf.worst_performer() == ("BBB", pytest.approx(-0.1))


def test_value_history_and_drawdown(pf):
    dates, values = pf.value_history()
    assert len(dates) == 3
    assert values == pytest.approx([200, 205, 210])
    assert pf.max_drawdown() == 0.0


def test_dunder_methods(pf):
    assert len(pf) == 2 and "aaa" in pf and "ZZZ" not in pf
    assert [h.symbol for h in pf] == ["AAA", "BBB"]


def test_add_merges_with_weighted_price(pf, make):
    pf.add(make([10, 11, 12], symbol="AAA"), 10, 14)
    h = pf.holdings["AAA"]
    assert h.qty == 20 and h.buy_price == pytest.approx(12)


def test_remove(pf):
    pf.remove("aaa")
    assert len(pf) == 1
    with pytest.raises(KeyError):
        pf.remove("AAA")


def test_validation(pf, make):
    s = make([1, 2])
    with pytest.raises(ValueError):
        pf.add(s, 0, 10)
    with pytest.raises(ValueError):
        pf.add(s, 1, -5)


def test_correlation_matrix_shape(pf):
    symbols, m = pf.correlation_matrix()
    assert symbols == ["AAA", "BBB"] and len(m) == 2
    assert m[0][0] == m[1][1] == 1.0 and m[0][1] == pytest.approx(m[1][0])
    assert -1 <= m[0][1] <= 1


def test_empty_portfolio():
    p = StockPortfolio()
    assert p.total_value() == 0 and p.weights() == {}
    assert p.best_performer() is None and p.value_history() == ([], [])
    assert p.correlation_matrix() == ([], [])
