import os
import time

import pytest

import config
from models.stock import Stock
from services import data_provider as dp
from services.data_provider import CSVProvider, YFinanceProvider, clean_dataframe, load_stock
from services.exceptions import DataError, SymbolNotFound

HEADER = "Date,Open,High,Low,Close,Volume\n"


def write(tmp_path, name, body):
    p = tmp_path / name
    p.write_text(body)
    return p


def test_all_bundled_samples_load_and_are_valid():
    provider = CSVProvider()
    for sym in config.SAMPLE_SYMBOLS:
        s = provider.get(sym)
        assert len(s) > 300 and min(s.closes()) > 0
        assert s.dates() == sorted(s.dates())


def test_negative_price_raises_data_error(tmp_path):
    p = write(tmp_path, "BAD.csv", HEADER + "2024-01-02,10,11,9,-1,100\n2024-01-03,10,11,9,10,100\n")
    with pytest.raises(DataError):
        Stock.from_csv(p)


def test_missing_column_raises(tmp_path):
    p = write(tmp_path, "BAD.csv", "Date,Open,Close\n2024-01-02,1,2\n2024-01-03,1,2\n")
    with pytest.raises(DataError, match="missing columns"):
        Stock.from_csv(p)


def test_garbage_and_empty_files_raise(tmp_path):
    with pytest.raises(DataError):
        Stock.from_csv(write(tmp_path, "E.csv", ""))
    with pytest.raises(DataError):
        Stock.from_csv(write(tmp_path, "G.csv", HEADER + "x,y,z,a,b,c\nq,w,e,r,t,y\n"))
    with pytest.raises(DataError):
        Stock.from_csv(tmp_path / "nope.csv")


def test_cleaning_sorts_drops_nan_and_duplicates(tmp_path):
    body = HEADER + "2024-01-03,2,3,1,2.5,10\n2024-01-02,1,2,0.5,1.5,10\n2024-01-04,,,,,\n2024-01-03,2,3,1,2.6,10\n"
    s = Stock.from_csv(write(tmp_path, "X.csv", body))
    assert len(s) == 2 and s.dates()[0] < s.dates()[1] and s.latest_price == 2.6


def test_clean_dataframe_is_case_insensitive():
    import pandas as pd

    df = pd.DataFrame({"date": ["2024-01-02", "2024-01-03"], "OPEN": [1, 2], "high": [2, 3], "low": [1, 1], "close": [1.5, 2.5], "volume": [5, 6]})
    assert list(clean_dataframe(df).columns) == dp.REQUIRED_COLUMNS


def test_csv_provider_unknown_symbol(tmp_path):
    with pytest.raises(SymbolNotFound):
        CSVProvider(tmp_path).get("NOPE")


def test_provider_polymorphism():
    assert all(hasattr(p, "get") for p in (CSVProvider(), YFinanceProvider()))
    assert issubclass(CSVProvider, dp.DataProvider) and issubclass(YFinanceProvider, dp.DataProvider)


def test_live_failure_falls_back_to_sample(monkeypatch, tmp_path):
    def boom(self, symbol):
        raise DataError("offline")

    monkeypatch.setattr(YFinanceProvider, "_download", boom)
    res = load_stock("AAPL", prefer_live=True, live=YFinanceProvider(tmp_path))
    assert res.stock.symbol == "AAPL" and "Live data unavailable" in res.notice


def test_unknown_symbol_when_offline_raises(monkeypatch, tmp_path):
    def boom(self, symbol):
        raise DataError("offline")

    monkeypatch.setattr(YFinanceProvider, "_download", boom)
    with pytest.raises(SymbolNotFound):
        load_stock("ZZZZ", live=YFinanceProvider(tmp_path))
    with pytest.raises(SymbolNotFound):
        load_stock("   ")


def test_yfinance_provider_writes_and_reuses_cache(monkeypatch, tmp_path):
    import pandas as pd

    calls = []
    frame = pd.DataFrame({"Date": ["2024-01-02", "2024-01-03", "2024-01-04"], "Open": [1, 2, 3], "High": [2, 3, 4], "Low": [1, 1, 2],
                          "Close": [1.5, 2.5, 3.5], "Volume": [10, 20, 30]})
    monkeypatch.setattr(YFinanceProvider, "_download", lambda self, s: calls.append(s) or frame)
    provider = YFinanceProvider(tmp_path)
    assert provider.get("NEW").latest_price == 3.5
    assert provider.get("NEW").latest_price == 3.5
    assert calls == ["NEW"]  # second call served from the cache
    # stale cache is used when the download fails
    old = time.time() - 3 * 24 * 3600
    os.utime(provider.cache_path("NEW"), (old, old))
    monkeypatch.setattr(YFinanceProvider, "_download", lambda self, s: (_ for _ in ()).throw(DataError("down")))
    assert provider.get("NEW").latest_price == 3.5


def test_clean_dataframe_flattens_multiindex():
    import pandas as pd
    from services.data_provider import clean_dataframe

    cols = pd.MultiIndex.from_tuples([
        ("Date", ""),
        ("Open", "AAPL"),
        ("High", "AAPL"),
        ("Low", "AAPL"),
        ("Close", "AAPL"),
        ("Volume", "AAPL"),
        ("Close", "DUPE"),
    ])
    df = pd.DataFrame(
        [
            ["2025-01-02", 100.0, 102.0, 99.0, 101.0, 1000, 999.0],
            ["2025-01-03", 101.0, 103.0, 100.0, 102.5, 1200, 999.0],
        ],
        columns=cols,
    )
    cleaned = clean_dataframe(df, "AAPL")
    assert list(cleaned.columns) == ["Date", "Open", "High", "Low", "Close", "Volume"]
    assert len(cleaned) == 2
    assert float(cleaned["Close"].iloc[0]) == 101.0


def test_unknown_symbol_raises_data_error():
    import pytest
    from services.data_provider import load_stock
    from services.exceptions import DataError

    with pytest.raises(DataError):
        load_stock("UNKNOWN_XYZ_999", prefer_live=False)
