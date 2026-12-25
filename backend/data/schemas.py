"""Pydantic models — the contract between every agent in the pipeline.

These are defined first because every downstream component (graph state, agents,
the FastAPI route) depends on them. Every agent must return valid instances of
these models; schema compliance is enforced and (in Phase 4) evaluated.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# --------------------------------------------------------------------------- #
# Profiling enums — the 5 dimensions collected from the investor
# --------------------------------------------------------------------------- #
class Market(str, Enum):
    INDIA = "india"   # BSE/NSE — .BO / .NS suffixes
    US = "us"         # NYSE/NASDAQ


class RiskAppetite(str, Enum):
    CONSERVATIVE = "conservative"
    MODERATE = "moderate"
    AGGRESSIVE = "aggressive"


class InvestorStyle(str, Enum):
    GROWTH = "growth"
    VALUE = "value"
    DIVIDEND = "dividend"
    INDEX_PASSIVE = "index_passive"
    CONTRARIAN = "contrarian"


class Sector(str, Enum):
    TECHNOLOGY = "technology"
    HEALTHCARE = "healthcare"
    FINANCE = "finance"
    ENERGY = "energy"
    CONSUMER = "consumer"
    INDUSTRIAL = "industrial"
    ANY = "any"


# --------------------------------------------------------------------------- #
# Inter-agent data models
# --------------------------------------------------------------------------- #
class InvestorProfile(BaseModel):
    """Raw investor preferences across the 5 profiling dimensions.

    This is the input to the pipeline (POST /analyze body) and the output the
    profiler agent validates.
    """

    market: Market
    risk_appetite: RiskAppetite
    budget: float = Field(..., gt=0, description="Investable amount; position-sizing context only, not used for trading")
    style: InvestorStyle
    sectors: list[Sector] = Field(..., min_length=1, description="Preferred sectors, or [ANY]")

    model_config = {"use_enum_values": True}


class InvestorContext(BaseModel):
    """Synthesized investor context produced by the personal agent."""

    summary: str = Field(..., description="Natural-language investor context string used to steer downstream agents")
    emphasis_metrics: list[str] = Field(
        default_factory=list,
        description="Metrics the quant agent should weight more heavily, derived from style",
    )
    profile: InvestorProfile


class QuantBreakdown(BaseModel):
    """Quantitative fundamentals scoring (/10) for a single stock."""

    pe_ratio: Optional[float] = None
    pb_ratio: Optional[float] = None
    ev_ebitda: Optional[float] = None
    revenue_growth: Optional[float] = Field(None, description="3-5yr revenue CAGR, as a fraction")
    eps_growth: Optional[float] = Field(None, description="3-5yr EPS CAGR, as a fraction")
    debt_to_equity: Optional[float] = None
    interest_coverage: Optional[float] = None
    roe: Optional[float] = None
    roic: Optional[float] = None
    income_statement_health: Optional[str] = None
    balance_sheet_strength: Optional[str] = None
    cash_flow_quality: Optional[str] = None
    score: float = Field(..., ge=0, le=10, description="Overall quantitative score out of 10")
    reasoning: str = Field("", description="How the score was derived")


class QualBreakdown(BaseModel):
    """Qualitative moat scoring (/10) for a single stock."""

    moat_type: Optional[str] = Field(None, description="brand / patent / regulatory / scale / network / none")
    pricing_power: Optional[str] = None
    network_effects: Optional[str] = None
    switching_costs: Optional[str] = None
    cost_advantages: Optional[str] = None
    score: float = Field(..., ge=0, le=10, description="Overall qualitative score out of 10")
    reasoning: str = Field("", description="How the score was derived")


class RedTeamReport(BaseModel):
    """Adversarial 'red team' review of a stock (Phase 5, Feature A).

    Produced by an agent explicitly prompted to argue AGAINST owning the stock,
    so the platform challenges its own recommendations instead of only justifying
    them. `thesis_fragility` is a qualitative LLM judgement (not a calibrated
    probability) — higher means the bull case is easier to break.
    """

    ticker: str
    bear_case: str = Field("", description="Strongest argument against owning this stock")
    key_risks: list[str] = Field(default_factory=list, description="2-4 concrete downside risks")
    what_would_break_it: list[str] = Field(
        default_factory=list, description="Conditions that would invalidate the bull thesis"
    )
    thesis_fragility: float = Field(
        ..., ge=0, le=10, description="0 = robust thesis, 10 = very fragile / easily broken"
    )
    reasoning: str = Field("", description="How the fragility assessment was reached")


class StockScore(BaseModel):
    """A fully scored stock: quant + qual breakdowns and the averaged final score."""

    ticker: str
    company_name: str
    quant: QuantBreakdown
    qual: QualBreakdown
    final_score: float = Field(..., ge=0, le=10, description="(quant.score + qual.score) / 2")

    # --- Phase 5, Feature B: quant/qual disagreement (deterministic, no LLM) ---
    divergence: float = Field(0.0, ge=0, le=10, description="abs(quant.score - qual.score)")
    divergence_flag: bool = Field(False, description="True when divergence >= threshold")
    divergence_type: str = Field(
        "aligned",
        description="aligned | strong_fundamentals_weak_moat | strong_moat_weak_fundamentals",
    )

    # --- Phase 5, Feature A: adversarial review (optional; filled after presenter) ---
    red_team: Optional[RedTeamReport] = None


class AnalysisResult(BaseModel):
    """The pipeline's final output, returned by POST /analyze."""

    profile: InvestorProfile
    investor_context: Optional[InvestorContext] = None
    tickers: list[str]
    rankings: list[StockScore] = Field(..., description="StockScores sorted by final_score descending")
    analysis_id: Optional[int] = Field(None, description="Database id; None if the run could not be saved")


class AnalysisSummary(BaseModel):
    """One line in the past-analyses list."""

    id: int
    created_at: datetime
    market: Market
    risk_appetite: RiskAppetite
    style: InvestorStyle
    sectors: list[Sector]
    tickers: list[str] = Field(..., description="Best-ranked first")
    top_score: Optional[float] = None
