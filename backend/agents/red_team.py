"""Red Team agent — adversarially reviews a ranked stock (Phase 5, Feature A).

Takes a stock's quant + qual breakdowns and is prompted to argue AGAINST owning
it, producing a structured bear case and a thesis-fragility score (/10). This is
the platform challenging its own recommendations rather than only justifying them.

Uses Llama 3.3 70B via Groq with the same JSON->Pydantic + retry-once-then-
fallback pattern as the other agents. `thesis_fragility` is a qualitative LLM
judgement, not a calibrated probability.
"""

from __future__ import annotations

import json

from backend.data.schemas import QualBreakdown, QuantBreakdown, RedTeamReport
from backend.llm.client import chat_json, load_prompt

_SYSTEM = None


def _system() -> str:
    global _SYSTEM
    if _SYSTEM is None:
        _SYSTEM = load_prompt("red_team")
    return _SYSTEM


def _fallback(ticker: str, reason: str) -> RedTeamReport:
    """Neutral, mid-fragility default when the LLM can't produce a valid review."""
    return RedTeamReport(
        ticker=ticker,
        bear_case="",
        key_risks=[],
        what_would_break_it=[],
        thesis_fragility=5.0,  # neutral: we genuinely don't know
        reasoning=f"[fallback] {reason}",
    )


def review(ticker: str, company_name: str, quant: QuantBreakdown, qual: QualBreakdown) -> RedTeamReport:
    """Produce an adversarial RedTeamReport for one stock."""
    bull = {
        "ticker": ticker,
        "company": company_name,
        "quant_score": quant.score,
        "quant_reasoning": quant.reasoning,
        "qual_score": qual.score,
        "moat_type": qual.moat_type,
        "qual_reasoning": qual.reasoning,
        "metrics": {
            "pe_ratio": quant.pe_ratio,
            "pb_ratio": quant.pb_ratio,
            "revenue_growth": quant.revenue_growth,
            "eps_growth": quant.eps_growth,
            "debt_to_equity": quant.debt_to_equity,
            "roe": quant.roe,
            "roic": quant.roic,
        },
    }
    user = (
        f"The pipeline ranked this stock as attractive. Argue the bear case.\n\n"
        f"Bull case so far (attack these specific claims):\n{json.dumps(bull, indent=2, default=str)}\n\n"
        f"Return ONLY the RedTeamReport JSON: bear_case, key_risks (array), "
        f"what_would_break_it (array), thesis_fragility (0-10), reasoning."
    )

    parsed = chat_json("red_team", _system(), user)
    if not isinstance(parsed, dict):
        return _fallback(ticker, "LLM returned no valid JSON after retry")

    parsed["ticker"] = ticker  # never trust the model to echo the ticker
    parsed.setdefault("reasoning", "")
    try:
        return RedTeamReport(**parsed)
    except Exception as e:
        return _fallback(ticker, f"LLM JSON failed schema validation: {e}")
