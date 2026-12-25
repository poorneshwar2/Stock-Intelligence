"""Database tables. Each class is one table; each attribute is one column."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import JSON, DateTime, ForeignKey, MetaData, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from backend.config import DATABASE_URL

# On the shared Postgres our tables live in their own "stocks" section (schema).
# SQLite, used for development, has no schemas.
SCHEMA = "stocks" if DATABASE_URL.startswith("postgresql") else None


class Base(DeclarativeBase):
    metadata = MetaData(schema=SCHEMA)


class Analysis(Base):
    """One row per pipeline run."""

    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    market: Mapped[str] = mapped_column(String(20))
    risk_appetite: Mapped[str] = mapped_column(String(20))
    style: Mapped[str] = mapped_column(String(20))
    budget: Mapped[float]
    sectors: Mapped[list[str]] = mapped_column(JSON)
    summary: Mapped[str] = mapped_column(Text, default="")
    # The complete result, so an old analysis reopens exactly as it was shown.
    result: Mapped[dict[str, Any]] = mapped_column(JSON)

    scores: Mapped[list["StockScoreRow"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan", order_by="StockScoreRow.rank"
    )


class StockScoreRow(Base):
    """One row per stock in a run — the headline numbers, easy to browse and compare."""

    __tablename__ = "stock_scores"

    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_id: Mapped[int] = mapped_column(ForeignKey(Analysis.id, ondelete="CASCADE"), index=True)
    rank: Mapped[int]
    ticker: Mapped[str] = mapped_column(String(20), index=True)
    company_name: Mapped[str] = mapped_column(String(200))
    final_score: Mapped[float]
    quant_score: Mapped[float]
    qual_score: Mapped[float]
    fragility: Mapped[Optional[float]]
    divergence_type: Mapped[str] = mapped_column(String(40))

    analysis: Mapped[Analysis] = relationship(back_populates="scores")
