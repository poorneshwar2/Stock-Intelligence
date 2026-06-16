"""Qualitative analyst agent — scores competitive moat /10 via Llama 3.3 70B.

Reasons over the company's business description (from yfinance) to assess moat,
pricing power, network effects, switching costs, and cost advantages. Retries
once on malformed JSON, then falls back to a low-confidence score.
"""

from __future__ import annotations

from backend.data.market_data import fetch_stock_data
from backend.data.schemas import QualBreakdown
from backend.llm.client import chat_json, load_prompt

_SYSTEM = None


def _system() -> str:
    global _SYSTEM
    if _SYSTEM is None:
        _SYSTEM = load_prompt("qual_analyst")
    return _SYSTEM


def _fallback(reason: str) -> QualBreakdown:
    return QualBreakdown(
        moat_type="unknown",
        pricing_power=None,
        network_effects=None,
        switching_costs=None,
        cost_advantages=None,
        score=3.0,  # low-confidence default
        reasoning=f"[fallback] {reason}",
    )


def score_qual(ticker: str, company_name: str, market: str = "us", data: dict | None = None) -> QualBreakdown:
    """Score a ticker's qualitative moat out of 10 using its description + Llama."""
    if data is None:
        data = fetch_stock_data(ticker, market)

    description = data.get("description")
    sector = data.get("sector")

    if not description:
        # No description to reason over; let the model use its own knowledge but
        # flag the lower grounding in the prompt.
        description = (
            "No company description was available from the data source. "
            "Assess the moat from general knowledge of this company, and reflect "
            "the reduced grounding in your reasoning."
        )

    user = (
        f"Assess the competitive moat of {company_name} ({ticker}).\n"
        f"Sector: {sector or 'unknown'}\n\n"
        f"Company description:\n{description}\n\n"
        f"Return ONLY a JSON object matching the QualBreakdown schema: moat_type "
        f"(brand/patent/regulatory/scale/network/none), pricing_power, "
        f"network_effects, switching_costs, cost_advantages (each weak/moderate/"
        f"strong), a numeric `score` 0-10, and a `reasoning` string."
    )

    parsed = chat_json("qual", _system(), user)
    if not isinstance(parsed, dict):
        return _fallback("LLM returned no valid JSON after retry")

    parsed.setdefault("reasoning", "")
    try:
        return QualBreakdown(**parsed)
    except Exception as e:
        return _fallback(f"LLM JSON failed schema validation: {e}")
