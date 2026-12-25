"""AgentState — the shared state object that flows through the LangGraph graph.

Each node reads from and writes to this TypedDict. The parallel quant/qual nodes
write into `quant_scores` / `qual_scores` lists via reducers so concurrent updates
from the Send() fan-out merge instead of overwriting.
"""

from __future__ import annotations

import operator
from typing import Annotated, Optional, TypedDict

from backend.data.schemas import (
    InvestorContext,
    InvestorProfile,
    QualBreakdown,
    QuantBreakdown,
    RedTeamReport,
    StockScore,
)


class ScoredQuant(TypedDict):
    ticker: str
    company_name: str
    breakdown: QuantBreakdown


class ScoredQual(TypedDict):
    ticker: str
    company_name: str
    breakdown: QualBreakdown


class RedTeamResult(TypedDict):
    ticker: str
    report: RedTeamReport


class AgentState(TypedDict, total=False):
    # Inputs / synthesized profile
    profile: InvestorProfile
    investor_context: Optional[InvestorContext]

    # Stock selection
    tickers: list[str]
    company_names: dict[str, str]          # ticker -> company name
    market_data: dict[str, dict]           # ticker -> fundamentals dict

    # Parallel scoring outputs. Annotated with operator.add so the fan-out
    # branches (one Send per ticker) append concurrently instead of clobbering.
    quant_scores: Annotated[list[ScoredQuant], operator.add]
    qual_scores: Annotated[list[ScoredQual], operator.add]

    # Ranked output (post-presenter)
    final_ranking: list[StockScore]

    # Phase 5: adversarial red-team reviews, fanned out one per ranked stock.
    # operator.add reducer merges the parallel Send() results.
    red_team_reports: Annotated[list[RedTeamResult], operator.add]

    # Trace / debug log
    messages: Annotated[list[str], operator.add]
