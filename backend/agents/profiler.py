"""Profiler agent — validates the incoming profile dict.

The most complex agent in terms of validation logic. Phase 1: coerces and
validates the raw request body into a strict InvestorProfile (Pydantic does the
heavy lifting; we add friendly normalization on top). Raises ValueError with a
clear message on bad input so the FastAPI route can return 422.
"""

from __future__ import annotations

from pydantic import ValidationError

from backend.data.schemas import InvestorProfile, Sector


def validate_profile(raw: dict) -> InvestorProfile:
    """Validate and normalize a raw profile dict into an InvestorProfile.

    Normalizations applied before validation:
      - lowercases string enum fields
      - accepts a single sector string or a list
      - de-duplicates sectors; if 'any' is present, collapses to ['any']
    """
    data = dict(raw)

    for key in ("market", "risk_appetite", "style"):
        if isinstance(data.get(key), str):
            data[key] = data[key].strip().lower()

    sectors = data.get("sectors")
    if isinstance(sectors, str):
        sectors = [sectors]
    if isinstance(sectors, list):
        norm = []
        for s in sectors:
            norm.append(s.strip().lower() if isinstance(s, str) else s)
        # de-dupe preserving order
        seen = set()
        deduped = [s for s in norm if not (s in seen or seen.add(s))]
        if Sector.ANY.value in deduped:
            deduped = [Sector.ANY.value]
        data["sectors"] = deduped

    try:
        return InvestorProfile(**data)
    except ValidationError as e:
        raise ValueError(f"Invalid investor profile: {e}") from e
