# DuneTrend: Stock Price Trend Analyzer (Project Report)

## 1. Objective
Build an object-oriented stock trend analysis tool that extracts meaningful price patterns using list comprehensions and visualises price behaviour over time with Matplotlib, wrapped in a polished, resume-ready dashboard.

## 2. Languages / Technologies Used
Python 3.12, Matplotlib (all charts), Streamlit + custom CSS (UI), pandas / numpy (loading and cleaning only), yfinance (optional live data), pytest (testing), Git / GitHub.

## 3. Approach
1. **Data layer**: `DataProvider` base class with `CSVProvider` (bundled sample data) and `YFinanceProvider` (cached live data, falls back to samples). Validation raises `DataError`.
2. **OOP models**: `PricePoint`, `Stock`, `Holding`, `StockPortfolio` using dataclasses, properties, class methods and dunder methods; composition (portfolio has holdings, holdings have stocks).
3. **Indicators in plain Python**: SMA, EMA, RSI (Wilder), returns, volatility, drawdown and correlation written with lists and comprehensions.
4. **Pattern detection with list comprehensions**: 15 detectors in `analysis/patterns.py`; the Pattern Lab shows the real source code next to the chart. A backtester measures average 5/10/20-day forward returns after each hit.
5. **Matplotlib charts**: price + moving averages (with candlestick option), volume, RSI, returns histogram, drawdown, allocation donut, compare, correlation heatmap and a Trend Score gauge, all in one theme.
6. **Themed dashboard**: launch screen, top command bar, tabs, bento cards and ticker dock; Desert Sand 60 % / Olive Drab 30 % / Signal Yellow 10 %.
7. **Testing**: pytest suite for indicators, patterns, backtest, portfolio, data validation, charts and the app.

Data flow:

```
CSV / yfinance -> DataProvider.get() -> validation -> Stock
   -> Stock methods (SMA, RSI, returns) -> PatternDetector (list comprehensions)
   -> ChartFactory (Matplotlib Figure) -> Streamlit UI
Stock objects -> StockPortfolio -> value, weights, P&L, correlation -> charts
```

## 4. Code Link
GitHub: _paste your repository link_
Live app: _paste your Streamlit link_

## 5. Output Screenshots (attach, minimum 8)
Save each into `docs/screenshots/` and embed here.

- [ ] Launch screen
- [ ] Overview (KPIs + gauge)
- [ ] Price + MA chart
- [ ] Pattern Lab with markers and code
- [ ] Backtest table
- [ ] Portfolio page
- [ ] Correlation heatmap
- [ ] Compare chart
- [ ] Exported report (see `docs/screenshots/example_report_TSLA.png` for a sample)
- [ ] `pytest` results in the terminal

## 6. Conclusion: What I Learned
- How OOP structures a real problem: `Stock` and `StockPortfolio` hold the data and behaviour, providers can be swapped thanks to inheritance and polymorphism.
- How list comprehensions express pattern rules compactly: each trading rule (for example a breakout) is a single readable line.
- Matplotlib customisation and theming: one palette, shared style rules and reusable `draw_*` functions that serve both the dashboard and the PDF export.
- Handling real data problems: validation, a custom `DataError`, caching and an offline fallback.
- Testing financial calculations against hand-computed values and tiny synthetic series.

**Limitations:** past patterns do not guarantee future results; the bundled sample data is synthetic; the portfolio does not convert currencies.
**Future scope:** more indicators (MACD, Bollinger Bands), price alerts, ML forecasting, a watchlist with persistence.
