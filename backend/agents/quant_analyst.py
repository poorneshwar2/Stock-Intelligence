"""Quantitative analyst agent — scores a stock's fundamentals /10 via Qwen3-32B.

Receives REAL yfinance fundamentals (Phase 2) and asks the LLM to score them.
On malformed JSON the client retries once; if it still fails, we return a
default low-confidence QuantBreakdown built from whatever metrics we have, so the
pipeline never crashes.
"""

from __future__ import annotations

import json

from backend.data.market_data import fetch_stock_data
from backend.data.schemas import QuantBreakdown
from backend.llm.client import chat_json, load_prompt

_SYSTEM = None


def _system() -> str:
    global _SYSTEM
    if _SYSTEM is None:
        _SYSTEM = load_prompt("quant_analyst")
    return _SYSTEM


def _fallback(data: dict, reason: str) -> QuantBreakdown:
    """Low-confidence default when the LLM can't produce a valid score."""
    return QuantBreakdown(
        pe_ratio=data.get("pe_ratio"),
        pb_ratio=data.get("pb_ratio"),
        ev_ebitda=data.get("ev_ebitda"),
        revenue_growth=data.get("revenue_growth"),
        eps_growth=data.get("eps_growth"),
        debt_to_equity=data.get("debt_to_equity"),
        interest_coverage=None,
        roe=data.get("roe"),
        roic=data.get("roic"),
        income_statement_health=None,
        balance_sheet_strength=None,
        cash_flow_quality=None,
        score=3.0,  # low-confidence default
        reasoning=f"[fallback] {reason}",
    )


def score_quant(ticker: str, market: str, emphasis: list[str] | None = None, data: dict | None = None) -> QuantBreakdown:
    """Score a ticker's fundamentals out of 10 using real data + Qwen reasoning.

    `data` may be a pre-fetched fetch_stock_data() dict (the node pre-fetches once
    so quant and qual share the same payload); if absent, we fetch here.
    """
    emphasis = emphasis or []
    if data is None:
        data = fetch_stock_data(ticker, market)

    if data.get("error"):
        return _fallback(data, data["error"])

    metrics = {
        k: data.get(k)
        for k in (
            "pe_ratio", "pb_ratio", "ev_ebitda", "revenue_growth", "eps_growth",
            "debt_to_equity", "roe", "roic", "market_cap", "current_price",
            "fifty_two_week_high", "fifty_two_week_low", "sector",
        )
    }
    user = (
        f"Score this stock's fundamentals out of 10.\n"
        f"Ticker: {ticker} ({data.get('company_name')})\n"
        f"Emphasize these metrics more heavily (from investor style): {emphasis or 'none'}\n\n"
        f"Real market data (yfinance). null means the metric was unavailable — "
        f"factor that uncertainty into your score, do not invent values:\n"
        f"{json.dumps(metrics, indent=2)}\n\n"
        f"Return ONLY a JSON object matching the QuantBreakdown schema with all "
        f"metric fields, a numeric `score` 0-10, and a `reasoning` string."
    )

    parsed = chat_json("quant", _system(), user)
    if not isinstance(parsed, dict):
        return _fallback(data, "LLM returned no valid JSON after retry")

    # Prefer real fetched metric values over any the model echoes back.
    parsed.setdefault("reasoning", "")
    for k in ("pe_ratio", "pb_ratio", "ev_ebitda", "revenue_growth", "eps_growth",
              "debt_to_equity", "roe", "roic"):
        if data.get(k) is not None:
            parsed[k] = data[k]

    try:
        return QuantBreakdown(**parsed)
    except Exception as e:
        return _fallback(data, f"LLM JSON failed schema validation: {e}")
