"""FastAPI app — single POST /analyze route that runs the LangGraph pipeline.

Run with:
    uvicorn backend.main:app --reload
or:
    python -m backend.main
"""

from __future__ import annotations

import logging
import time
from typing import Any

# Initialize tracing FIRST — before any module that constructs the OpenAI
# client is imported, so the OpenAI auto-instrumentor can patch the SDK.
from backend.observability import get_tracer, init_observability

init_observability()

from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.agents.profiler import validate_profile
from backend.config import ALLOWED_ORIGINS
from backend.data.schemas import AnalysisResult, AnalysisSummary
from backend.db import store
from backend.graph.workflow import create_workflow

_tracer = get_tracer()
logger = logging.getLogger("stock-intel")

app = FastAPI(title="Stock Intelligence Platform", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Compile the graph once at startup; it is stateless and reusable per request.
_workflow = create_workflow()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/analyze", response_model=AnalysisResult)
def analyze(profile: dict[str, Any] = Body(...)) -> AnalysisResult:
    """Run the full agent pipeline and return ranked stocks.

    Body: a raw investor-profile JSON. The profiler agent is the single
    validation authority — it normalizes (lowercasing, single-string sectors,
    'any' collapse) and validates into a strict InvestorProfile, returning 422
    on bad input.
    """
    try:
        validated = validate_profile(profile)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    def _v(x: Any) -> str:
        return x if isinstance(x, str) else getattr(x, "value", str(x))

    sectors_str = ", ".join(_v(s) for s in validated.sectors)

    with _tracer.start_as_current_span("pipeline") as span:
        span.set_attribute("pipeline.market", _v(validated.market))
        span.set_attribute("pipeline.style", _v(validated.style))
        span.set_attribute("pipeline.risk", _v(validated.risk_appetite))
        span.set_attribute("pipeline.sectors", sectors_str)
        start = time.perf_counter()
        try:
            final_state = _workflow.invoke({"profile": validated})
        except Exception as e:
            span.record_exception(e)
            span.set_attribute("pipeline.duration_ms", round((time.perf_counter() - start) * 1000, 1))
            raise
        span.set_attribute("pipeline.duration_ms", round((time.perf_counter() - start) * 1000, 1))

    result = AnalysisResult(
        profile=validated,
        investor_context=final_state.get("investor_context"),
        tickers=final_state.get("tickers", []),
        rankings=final_state.get("final_ranking", []),
    )
    try:
        result.analysis_id = store.save_analysis(result)
    except Exception:  # a finished run is still worth showing if saving fails
        logger.exception("Could not save the analysis")
    return result


@app.get("/analyses", response_model=list[AnalysisSummary])
def past_analyses() -> list[AnalysisSummary]:
    """The 50 most recent runs, newest first."""
    return store.list_analyses()


@app.get("/analyses/{analysis_id}", response_model=AnalysisResult)
def past_analysis(analysis_id: int) -> AnalysisResult:
    """One saved run in full."""
    result = store.get_analysis(analysis_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return result


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
