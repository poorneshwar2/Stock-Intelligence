"""Personal agent — synthesizes the profile into an investor context via an LLM.

The LLM writes the natural-language context string and picks emphasis metrics.
If the LLM output is unusable, we fall back to deterministic synthesis so the
pipeline always has a valid InvestorContext.
"""

from __future__ import annotations

import json

from backend.data.schemas import InvestorContext, InvestorProfile, InvestorStyle
from backend.llm.client import chat_json, load_prompt

# Deterministic style -> emphasis mapping, used as fallback and as a hint.
_STYLE_EMPHASIS: dict[str, list[str]] = {
    InvestorStyle.GROWTH.value: ["growth"],
    InvestorStyle.VALUE.value: ["valuation", "quality"],
    InvestorStyle.DIVIDEND.value: ["quality", "safety"],
    InvestorStyle.INDEX_PASSIVE.value: ["safety"],
    InvestorStyle.CONTRARIAN.value: ["valuation"],
}

_VALID_EMPHASIS = {"valuation", "growth", "quality", "safety"}


def _vals(profile: InvestorProfile):
    market = profile.market if isinstance(profile.market, str) else profile.market.value
    risk = profile.risk_appetite if isinstance(profile.risk_appetite, str) else profile.risk_appetite.value
    style = profile.style if isinstance(profile.style, str) else profile.style.value
    sectors = [s if isinstance(s, str) else s.value for s in profile.sectors]
    return market, risk, style, sectors


def _fallback(profile: InvestorProfile) -> InvestorContext:
    market, risk, style, sectors = _vals(profile)
    emphasis = _STYLE_EMPHASIS.get(style, [])
    summary = (
        f"A {risk}-risk {style} investor in the {market.upper()} market with a "
        f"budget of {profile.budget:,.0f}, focused on sector(s): {', '.join(sectors)}. "
        f"Prioritize {', '.join(emphasis) if emphasis else 'balanced fundamentals'} "
        f"when evaluating quantitative metrics."
    )
    return InvestorContext(summary=summary, emphasis_metrics=emphasis, profile=profile)


def synthesize(profile: InvestorProfile) -> InvestorContext:
    """Produce an InvestorContext, preferring the LLM, falling back to heuristic."""
    market, risk, style, sectors = _vals(profile)
    user = (
        f"Synthesize an investor context from this profile:\n"
        f"market={market}, risk_appetite={risk}, style={style}, "
        f"budget={profile.budget}, sectors={sectors}\n\n"
        f"Default emphasis for this style is {_STYLE_EMPHASIS.get(style, [])}.\n"
        f"Return ONLY JSON: {{\"summary\": str, \"emphasis_metrics\": "
        f"[subset of valuation/growth/quality/safety]}}."
    )
    parsed = chat_json("personal", load_prompt("personal"), user)
    if not isinstance(parsed, dict) or not parsed.get("summary"):
        return _fallback(profile)

    emphasis = [m for m in parsed.get("emphasis_metrics", []) if m in _VALID_EMPHASIS]
    if not emphasis:
        emphasis = _STYLE_EMPHASIS.get(style, [])

    return InvestorContext(
        summary=str(parsed["summary"]),
        emphasis_metrics=emphasis,
        profile=profile,
    )
