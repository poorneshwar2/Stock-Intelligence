"""Presenter agent — averages quant + qual scores, ranks, flags disagreement.

Pure arithmetic, no LLM call. Combines the parallel scoring outputs into the
final ranked list and computes the Phase 5 (Feature B) quant/qual divergence —
the most informative signal the simple average would otherwise hide.
"""

from __future__ import annotations

from backend.data.schemas import QualBreakdown, QuantBreakdown, StockScore

# A quant/qual gap at or above this (on the 0-10 scale) is treated as a
# meaningful disagreement worth surfacing rather than averaging away.
DIVERGENCE_THRESHOLD = 4.0


def classify_divergence(quant_score: float, qual_score: float) -> tuple[float, bool, str]:
    """Return (divergence, flag, type) for a quant/qual score pair.

    type is one of:
      - "strong_fundamentals_weak_moat"  (quant >> qual: cheap/profitable but no durable edge)
      - "strong_moat_weak_fundamentals"  (qual >> quant: great franchise, stretched/weak numbers)
      - "aligned"                        (the two analysts broadly agree)
    """
    divergence = round(abs(quant_score - qual_score), 2)
    flag = divergence >= DIVERGENCE_THRESHOLD
    if not flag:
        return divergence, False, "aligned"
    if quant_score > qual_score:
        return divergence, True, "strong_fundamentals_weak_moat"
    return divergence, True, "strong_moat_weak_fundamentals"


def present(
    quant_by_ticker: dict[str, tuple[str, QuantBreakdown]],
    qual_by_ticker: dict[str, tuple[str, QuantBreakdown]],
) -> list[StockScore]:
    """Merge quant and qual breakdowns into ranked StockScores.

    Args map ticker -> (company_name, breakdown). Final score is the simple
    average of the two sub-scores; results are sorted by final_score descending.
    Divergence fields are computed deterministically (no LLM).
    """
    scores: list[StockScore] = []
    for ticker, (company_name, quant) in quant_by_ticker.items():
        qual_entry = qual_by_ticker.get(ticker)
        if qual_entry is None:
            continue
        _, qual = qual_entry
        final = round((quant.score + qual.score) / 2, 2)
        divergence, flag, dtype = classify_divergence(quant.score, qual.score)
        scores.append(
            StockScore(
                ticker=ticker,
                company_name=company_name,
                quant=quant,
                qual=qual,
                final_score=final,
                divergence=divergence,
                divergence_flag=flag,
                divergence_type=dtype,
            )
        )
    scores.sort(key=lambda s: s.final_score, reverse=True)
    return scores
