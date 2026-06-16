"""Presenter agent — averages quant + qual scores, ranks descending.

Simplest agent: pure arithmetic, no LLM call needed. Combines the parallel
scoring outputs into the final ranked list.
"""

from __future__ import annotations

from backend.data.schemas import QualBreakdown, QuantBreakdown, StockScore


def present(
    quant_by_ticker: dict[str, tuple[str, QuantBreakdown]],
    qual_by_ticker: dict[str, tuple[str, QualBreakdown]],
) -> list[StockScore]:
    """Merge quant and qual breakdowns into ranked StockScores.

    Args map ticker -> (company_name, breakdown). Final score is the simple
    average of the two sub-scores; results are sorted by final_score descending.
    """
    scores: list[StockScore] = []
    for ticker, (company_name, quant) in quant_by_ticker.items():
        qual_entry = qual_by_ticker.get(ticker)
        if qual_entry is None:
            continue
        _, qual = qual_entry
        final = round((quant.score + qual.score) / 2, 2)
        scores.append(
            StockScore(
                ticker=ticker,
                company_name=company_name,
                quant=quant,
                qual=qual,
                final_score=final,
            )
        )
    scores.sort(key=lambda s: s.final_score, reverse=True)
    return scores
