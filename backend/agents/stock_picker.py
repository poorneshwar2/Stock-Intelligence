"""Stock-picker agent — selects N tickers from the curated universe via an LLM.

The candidate list is filtered by market + sector first, then handed to the LLM,
which chooses N names that best fit the investor context. The LLM may only pick
from the candidates (we validate its output against them). If the LLM fails or
returns nothing valid, we fall back to a deterministic round-robin across sectors
so picks are diverse rather than all from one sector.
"""

from __future__ import annotations

import json

from backend.config import NUM_PICKS
from backend.data.schemas import InvestorContext
from backend.data.ticker_universe import filter_universe
from backend.llm.client import chat_json, load_prompt


def _round_robin(matches: list[tuple[str, str, str]], n: int) -> list[tuple[str, str]]:
    """Deterministic diverse fallback: cycle through sectors picking one each."""
    by_sector: dict[str, list[tuple[str, str]]] = {}
    for ticker, name, sector in matches:
        by_sector.setdefault(sector, []).append((ticker, name))
    out: list[tuple[str, str]] = []
    while len(out) < n and any(by_sector.values()):
        for sector in list(by_sector.keys()):
            if by_sector[sector]:
                out.append(by_sector[sector].pop(0))
                if len(out) == n:
                    break
    return out


def pick_stocks(context: InvestorContext, n: int = NUM_PICKS) -> list[tuple[str, str]]:
    """Return up to n (ticker, company_name) tuples matching the profile."""
    profile = context.profile
    market = profile.market if isinstance(profile.market, str) else profile.market.value
    sectors = [s if isinstance(s, str) else s.value for s in profile.sectors]

    matches = filter_universe(market, sectors)
    if not matches:
        matches = filter_universe(market, ["any"])
    if not matches:
        return []

    candidate_lookup = {t: name for t, name, _ in matches}
    candidates_json = json.dumps(
        [{"ticker": t, "company_name": name, "sector": sec} for t, name, sec in matches],
        indent=2,
    )
    user = (
        f"Investor context:\n{context.summary}\n\n"
        f"Choose exactly {n} tickers from this candidate list that best fit the "
        f"investor's risk appetite and style. Pick only from these candidates.\n\n"
        f"{candidates_json}\n\n"
        f'Return ONLY a JSON array: [{{"ticker": "...", "company_name": "..."}}, ...]'
    )

    parsed = chat_json("stock_picker", load_prompt("stock_picker"), user)

    picks: list[tuple[str, str]] = []
    if isinstance(parsed, list):
        seen = set()
        for item in parsed:
            t = item.get("ticker") if isinstance(item, dict) else None
            if t in candidate_lookup and t not in seen:
                picks.append((t, candidate_lookup[t]))
                seen.add(t)
            if len(picks) == n:
                break

    if not picks:
        # LLM unusable -> deterministic diverse fallback.
        picks = _round_robin(matches, n)

    return picks[:n]
