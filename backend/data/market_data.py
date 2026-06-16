"""Market-data layer — real yfinance integration (Phase 2).

`fetch_stock_data(ticker, market)` pulls live fundamentals from Yahoo Finance and
returns a dict the quant and qual agents consume. Every metric is fetched
defensively: if yfinance omits a field (common for some tickers/exchanges), the
value is set to None rather than crashing the run.

Suffix logic:
  - India  -> ensure an .NS (NSE) or .BO (BSE) suffix
  - US     -> use the ticker as-is
"""

from __future__ import annotations

from typing import Any, Optional

import yfinance as yf


def resolve_symbol(ticker: str, market: str, exchange: str = "NSE") -> str:
    """Apply the exchange suffix for India; pass US tickers through unchanged.

    `exchange` selects NSE (.NS, default) or BSE (.BO) when one isn't already present.
    """
    if market == "india" and not (ticker.endswith(".NS") or ticker.endswith(".BO")):
        return f"{ticker}.{'BO' if exchange.upper() == 'BSE' else 'NS'}"
    return ticker


def _g(info: dict, *keys: str) -> Optional[Any]:
    """Return the first present, non-null value among keys; else None."""
    for k in keys:
        v = info.get(k)
        if v is not None:
            return v
    return None


def _pct(v: Optional[float]) -> Optional[float]:
    """yfinance returns growth/ratios as fractions already; just pass through if numeric."""
    return float(v) if isinstance(v, (int, float)) else None


def fetch_stock_data(ticker: str, market: str) -> dict:
    """Fetch live fundamentals for a ticker. Never raises on missing fields.

    Returns a dict with: symbol, current_price, pe_ratio, pb_ratio, ev_ebitda,
    revenue_growth, eps_growth, debt_to_equity, roe, roic, market_cap, sector,
    fifty_two_week_high, fifty_two_week_low, company_name, description, and an
    `error` key (None on success, message string if the whole fetch failed).
    """
    symbol = resolve_symbol(ticker, market)
    base = {
        "symbol": symbol,
        "ticker": ticker,
        "current_price": None,
        "pe_ratio": None,
        "pb_ratio": None,
        "ev_ebitda": None,
        "revenue_growth": None,
        "eps_growth": None,
        "debt_to_equity": None,
        "roe": None,
        "roic": None,
        "market_cap": None,
        "sector": None,
        "fifty_two_week_high": None,
        "fifty_two_week_low": None,
        "company_name": ticker,
        "description": None,
        "error": None,
    }

    try:
        info = yf.Ticker(symbol).info or {}
    except Exception as e:  # network error, delisted, rate limit, etc.
        base["error"] = f"yfinance fetch failed for {symbol}: {e}"
        return base

    if not info:
        base["error"] = f"yfinance returned no data for {symbol}"
        return base

    # yfinance reports debtToEquity as a percentage (e.g. 145.0 == 1.45x);
    # normalize to a ratio so it matches the quant agent's expectations.
    raw_de = _g(info, "debtToEquity")
    debt_to_equity = round(raw_de / 100, 4) if isinstance(raw_de, (int, float)) else None

    base.update(
        {
            "current_price": _g(info, "currentPrice", "regularMarketPrice", "previousClose"),
            "pe_ratio": _g(info, "trailingPE", "forwardPE"),
            "pb_ratio": _g(info, "priceToBook"),
            "ev_ebitda": _g(info, "enterpriseToEbitda"),
            "revenue_growth": _pct(_g(info, "revenueGrowth")),
            # yfinance has no clean 3-5yr EPS CAGR; earningsGrowth (YoY) is the best proxy.
            "eps_growth": _pct(_g(info, "earningsGrowth", "earningsQuarterlyGrowth")),
            "debt_to_equity": debt_to_equity,
            "roe": _pct(_g(info, "returnOnEquity")),
            # ROIC is not directly exposed; returnOnAssets is the closest available proxy.
            "roic": _pct(_g(info, "returnOnCapital", "returnOnAssets")),
            "market_cap": _g(info, "marketCap"),
            "sector": _g(info, "sector"),
            "fifty_two_week_high": _g(info, "fiftyTwoWeekHigh"),
            "fifty_two_week_low": _g(info, "fiftyTwoWeekLow"),
            "company_name": _g(info, "longName", "shortName") or ticker,
            "description": _g(info, "longBusinessSummary"),
        }
    )
    return base
