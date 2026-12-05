"""Portfolio tab: add holdings, P&L, allocation, value history, correlation."""
from __future__ import annotations

import streamlit as st

import config
from models.portfolio import StockPortfolio
from services.exceptions import DataError
from ui.components import card, empty_state, html_table, kpi, money, pct, tone_of
from ui.layout import AppContext, get_stock
from visuals.charts import ChartFactory

DEMO = {"AAPL": 10, "MSFT": 5, "TCS.NS": 4, "RELIANCE.NS": 6}


def _load_demo(portfolio: StockPortfolio, live: bool) -> None:
    for sym, qty in DEMO.items():
        stock = get_stock(sym, live).stock
        buy = stock[max(-126, -len(stock))].close  # price about six months ago
        portfolio.add(stock, qty, buy)


def render(ctx: AppContext) -> None:
    portfolio: StockPortfolio = st.session_state["portfolio"]

    with card("pf_form", "Add a holding"):
        with st.form("add_holding", clear_on_submit=False):
            c = st.columns([1.4, 1, 1.2, 1], vertical_alignment="bottom")
            sym = c[0].text_input("Symbol", value=ctx.symbol, key="pf_symbol")
            qty = c[1].number_input("Quantity", min_value=1.0, value=10.0, step=1.0, key="pf_qty")
            price = c[2].number_input("Buy price (0 = latest close)", min_value=0.0, value=0.0, step=1.0, key="pf_price")
            submitted = c[3].form_submit_button("Add holding", width="stretch")
        b1, b2, _ = st.columns([1, 1, 3])
        if b1.button("Load demo portfolio", key="pf_demo", width="stretch"):
            try:
                _load_demo(portfolio, ctx.live)
                st.toast("Demo portfolio loaded")
            except (DataError, ValueError) as exc:
                st.toast(f"Could not load demo: {exc}", icon="\u26a0\ufe0f")
        if len(portfolio) and b2.button("Clear all", key="pf_clear", width="stretch"):
            portfolio.holdings.clear()

    if submitted:
        try:
            result = get_stock(sym, ctx.live)
            portfolio.add(result.stock, qty, price or result.stock.latest_price)
            st.toast(f"Added {result.stock.symbol}")
        except (DataError, ValueError) as exc:
            st.toast(str(exc), icon="\u26a0\ufe0f")
            st.error(str(exc))

    if len(portfolio) == 0:
        empty_state("Your portfolio is empty. Add a holding above or load the demo portfolio.")
        return

    sign = "$"  # mixed-currency portfolios are shown in plain numbers with $ as a neutral marker
    best, worst = portfolio.best_performer(), portfolio.worst_performer()
    k = st.columns(5)
    with k[0]:
        kpi("Invested", money(portfolio.invested(), sign))
    with k[1]:
        kpi("Value", money(portfolio.total_value(), sign), accent=True)
    with k[2]:
        kpi("Profit / loss", money(portfolio.pnl(), sign), pct(portfolio.pnl_pct()), tone_of(portfolio.pnl()))
    with k[3]:
        kpi("Best", best[0], pct(best[1]), tone_of(best[1]))
    with k[4]:
        kpi("Worst", worst[0], pct(worst[1]), tone_of(worst[1]))
    st.markdown("<div class='card-note' style='margin:-0.2rem 0 .6rem;'>Totals converted to USD at fixed demo rates.</div>", unsafe_allow_html=True)

    left, right = st.columns([1.5, 1], gap="medium")
    with left:
        with card("pf_table", "Holdings", note=f"max drawdown {pct(portfolio.max_drawdown())}"):
            weights = portfolio.weights()
            rows = [
                [
                    h.symbol,
                    f"{h.qty:g}",
                    f"{config.currency_symbol(h.symbol)}{h.buy_price:,.2f}",
                    f"{config.currency_symbol(h.symbol)}{h.stock.latest_price:,.2f}",
                    f"${h.market_value * config.fx_rate_to_usd(h.symbol):,.2f}",
                    (
                        f"{'+' if h.pnl >= 0 else '-'}${abs(h.pnl * config.fx_rate_to_usd(h.symbol)):,.2f}",
                        tone_of(h.pnl),
                    ),
                    (pct(h.pnl_pct), tone_of(h.pnl_pct)),
                    pct(weights[h.symbol], signed=False),
                ]
                for h in portfolio
            ]
            st.markdown(html_table(["Symbol", "Qty", "Buy", "Last", "Value", "P&L", "P&L %", "Weight"], rows), unsafe_allow_html=True)
            r1, r2 = st.columns([2, 1], vertical_alignment="bottom")
            target = r1.selectbox("Remove holding", list(portfolio.holdings), key="pf_remove_sel")
            if r2.button("Remove", key="pf_remove_btn", width="stretch"):
                portfolio.remove(target)
                st.rerun()
    with right:
        with card("pf_donut"):
            st.pyplot(ChartFactory.allocation_donut(portfolio.weights(), f"{len(portfolio)} holdings"))

    dates, values = portfolio.value_history()
    a, b = st.columns([1.5, 1], gap="medium")
    with a:
        with card("pf_value"):
            if len(dates) >= 2:
                st.pyplot(ChartFactory.value_history(dates, values, portfolio.invested(), sign))
            else:
                empty_state("Holdings share fewer than 2 trading days; cannot draw a history.")
    with b:
        with card("pf_corr"):
            syms, matrix = portfolio.correlation_matrix()
            st.pyplot(ChartFactory.correlation_heatmap(syms, matrix))
    st.markdown(
        "<div class='card-note'>Value history is a what-if: today's quantities priced over past dates. Mixed currencies are not converted.</div>",
        unsafe_allow_html=True,
    )
