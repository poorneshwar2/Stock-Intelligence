"""Saving and loading analyses. The rest of the app only uses these functions."""

from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
from threading import Lock
from typing import Optional

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from backend.config import DATABASE_URL
from backend.data.schemas import AnalysisResult, AnalysisSummary
from backend.db.models import Analysis, Base, StockScoreRow


_setup_lock = Lock()


def _connect() -> sessionmaker[Session]:
    # Requests run in threads; without the lock, two could create the tables at once.
    with _setup_lock:
        return _sessions()


@lru_cache(maxsize=1)
def _sessions() -> sessionmaker[Session]:
    """Connect on first use and create any missing tables."""
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    Base.metadata.create_all(engine)
    return sessionmaker(engine)


def _utc(value: datetime) -> datetime:
    """SQLite returns our UTC times with no timezone; Postgres returns them in the server's."""
    return value.astimezone(timezone.utc) if value.tzinfo else value.replace(tzinfo=timezone.utc)


def save_analysis(result: AnalysisResult) -> int:
    """Store one finished run and return its id."""
    data = result.model_dump(mode="json", exclude={"analysis_id"})
    profile = data["profile"]
    row = Analysis(
        market=profile["market"],
        risk_appetite=profile["risk_appetite"],
        style=profile["style"],
        budget=profile["budget"],
        sectors=profile["sectors"],
        summary=result.investor_context.summary if result.investor_context else "",
        result=data,
        scores=[
            StockScoreRow(
                rank=rank,
                ticker=s.ticker,
                company_name=s.company_name,
                final_score=s.final_score,
                quant_score=s.quant.score,
                qual_score=s.qual.score,
                fragility=s.red_team.thesis_fragility if s.red_team else None,
                divergence_type=s.divergence_type,
            )
            for rank, s in enumerate(result.rankings, start=1)
        ],
    )
    with _connect().begin() as session:
        session.add(row)
        session.flush()
        return row.id


def list_analyses(limit: int = 50) -> list[AnalysisSummary]:
    """Newest first, without the full result."""
    query = (
        select(Analysis)
        .options(selectinload(Analysis.scores))
        .order_by(Analysis.created_at.desc(), Analysis.id.desc())
        .limit(limit)
    )
    with _connect()() as session:
        return [
            AnalysisSummary(
                id=a.id,
                created_at=_utc(a.created_at),
                market=a.market,
                risk_appetite=a.risk_appetite,
                style=a.style,
                sectors=a.sectors,
                tickers=[s.ticker for s in a.scores],
                top_score=a.scores[0].final_score if a.scores else None,
            )
            for a in session.scalars(query)
        ]


def get_analysis(analysis_id: int) -> Optional[AnalysisResult]:
    """Reload one full result, or None if there is no such run."""
    with _connect()() as session:
        row = session.get(Analysis, analysis_id)
        return AnalysisResult(**row.result, analysis_id=row.id) if row else None
