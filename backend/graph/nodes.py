"""Node functions registered in the LangGraph StateGraph.

Each node reads from AgentState, calls the corresponding agent, and returns a
partial state update. The research_orchestrator is a conditional edge that uses
Send() to fan out one quant + one qual task per ticker, which run in parallel.
"""

from __future__ import annotations

import json

from langgraph.types import Send

from backend.agents import (
    personal,
    presenter,
    profiler,
    qual_analyst,
    quant_analyst,
    red_team,
    stock_picker,
)
from backend.config import MODEL_BASIC, MODEL_REASONING
from backend.data.market_data import fetch_stock_data
from backend.graph.state import AgentState
from backend.observability import get_tracer

_tracer = get_tracer()


def _short(obj, limit: int = 600) -> str:
    """Serialize a small input/output snapshot for a span attribute (truncated)."""
    try:
        s = json.dumps(obj, default=str)
    except Exception:
        s = str(obj)
    return s if len(s) <= limit else s[:limit] + "…"


# --------------------------------------------------------------------------- #
# Sequential nodes
# --------------------------------------------------------------------------- #
def profiler_node(state: AgentState) -> dict:
    with _tracer.start_as_current_span("profiler") as span:
        span.set_attribute("agent.name", "profiler")
        span.set_attribute("agent.model", "none (deterministic validation)")
        try:
            # Already validated by the route; re-affirm here for idempotency.
            profile = state["profile"]
            span.set_attribute("agent.input", _short(profile.model_dump()))
            span.set_attribute("agent.output", _short(profile.model_dump()))
            return {"profile": profile, "messages": ["profiler: profile validated"]}
        except Exception as e:
            span.record_exception(e)
            raise


def personal_node(state: AgentState) -> dict:
    with _tracer.start_as_current_span("personal") as span:
        span.set_attribute("agent.name", "personal")
        span.set_attribute("agent.model", MODEL_BASIC)
        try:
            span.set_attribute("agent.input", _short(state["profile"].model_dump()))
            context = personal.synthesize(state["profile"])
            span.set_attribute(
                "agent.output",
                _short({"summary": context.summary, "emphasis_metrics": context.emphasis_metrics}),
            )
            return {"investor_context": context, "messages": ["personal: context synthesized"]}
        except Exception as e:
            span.record_exception(e)
            raise


def stock_picker_node(state: AgentState) -> dict:
    with _tracer.start_as_current_span("stock_picker") as span:
        span.set_attribute("agent.name", "stock_picker")
        span.set_attribute("agent.model", MODEL_BASIC)
        try:
            ctx = state["investor_context"]
            span.set_attribute("agent.input", _short({"summary": ctx.summary}))
            picks = stock_picker.pick_stocks(ctx)
            tickers = [t for t, _ in picks]
            names = {t: n for t, n in picks}
            # Pre-fetch live fundamentals once per ticker so quant AND qual share
            # the same yfinance payload (one network call per ticker, not two).
            market = state["profile"].market
            market = market if isinstance(market, str) else market.value
            market_data = {t: fetch_stock_data(t, market) for t in tickers}
            span.set_attribute("agent.output", _short(tickers))
            span.set_attribute("agent.tickers", ", ".join(tickers))
            return {
                "tickers": tickers,
                "company_names": names,
                "market_data": market_data,
                "messages": [f"stock_picker: selected {tickers}"],
            }
        except Exception as e:
            span.record_exception(e)
            raise


# --------------------------------------------------------------------------- #
# Parallel fan-out: research orchestrator + per-ticker scoring nodes
# --------------------------------------------------------------------------- #
def research_orchestrator(state: AgentState) -> list[Send]:
    """Conditional edge: emit one quant Send and one qual Send per ticker.

    Returning a list of Send objects is LangGraph's parallel fan-out API. All
    emitted nodes run concurrently; their outputs merge via the operator.add
    reducers on quant_scores / qual_scores.
    """
    sends: list[Send] = []
    market = state["profile"].market
    market = market if isinstance(market, str) else market.value
    emphasis = state["investor_context"].emphasis_metrics if state.get("investor_context") else []
    market_data = state.get("market_data", {})
    for ticker in state["tickers"]:
        payload = {
            "ticker": ticker,
            "company_name": state["company_names"][ticker],
            "market": market,
            "emphasis": emphasis,
            "data": market_data.get(ticker),  # pre-fetched yfinance dict
        }
        sends.append(Send("quant_analyst", payload))
        sends.append(Send("qual_analyst", payload))
    return sends


def quant_node(payload: dict) -> dict:
    ticker = payload["ticker"]
    with _tracer.start_as_current_span("quant_analyst") as span:
        span.set_attribute("agent.name", "quant_analyst")
        span.set_attribute("agent.model", MODEL_REASONING)
        span.set_attribute("agent.tickers", ticker)
        span.set_attribute(
            "agent.input",
            _short({"ticker": ticker, "emphasis": payload.get("emphasis"), "market": payload.get("market")}),
        )
        try:
            breakdown = quant_analyst.score_quant(
                ticker, payload["market"], payload.get("emphasis"), data=payload.get("data")
            )
            span.set_attribute("agent.score", breakdown.score)
            span.set_attribute("agent.output", _short(breakdown.model_dump()))
            return {
                "quant_scores": [
                    {"ticker": ticker, "company_name": payload["company_name"], "breakdown": breakdown}
                ]
            }
        except Exception as e:
            span.record_exception(e)
            raise


def qual_node(payload: dict) -> dict:
    ticker = payload["ticker"]
    with _tracer.start_as_current_span("qual_analyst") as span:
        span.set_attribute("agent.name", "qual_analyst")
        span.set_attribute("agent.model", MODEL_REASONING)
        span.set_attribute("agent.tickers", ticker)
        span.set_attribute("agent.input", _short({"ticker": ticker, "company_name": payload["company_name"]}))
        try:
            breakdown = qual_analyst.score_qual(
                ticker, payload["company_name"], market=payload["market"], data=payload.get("data")
            )
            span.set_attribute("agent.score", breakdown.score)
            span.set_attribute("agent.output", _short(breakdown.model_dump()))
            return {
                "qual_scores": [
                    {"ticker": ticker, "company_name": payload["company_name"], "breakdown": breakdown}
                ]
            }
        except Exception as e:
            span.record_exception(e)
            raise


# --------------------------------------------------------------------------- #
# Final node
# --------------------------------------------------------------------------- #
def presenter_node(state: AgentState) -> dict:
    with _tracer.start_as_current_span("presenter") as span:
        span.set_attribute("agent.name", "presenter")
        span.set_attribute("agent.model", "none (deterministic average + sort)")
        try:
            quant_by = {s["ticker"]: (s["company_name"], s["breakdown"]) for s in state.get("quant_scores", [])}
            qual_by = {s["ticker"]: (s["company_name"], s["breakdown"]) for s in state.get("qual_scores", [])}
            span.set_attribute("agent.input", _short({"tickers": list(quant_by.keys())}))
            ranking = presenter.present(quant_by, qual_by)
            if ranking:
                # Top-pick score is the most useful single number for this span.
                span.set_attribute("agent.score", ranking[0].final_score)
            span.set_attribute(
                "agent.output",
                _short([{"ticker": r.ticker, "final_score": r.final_score} for r in ranking]),
            )
            return {"final_ranking": ranking, "messages": [f"presenter: ranked {len(ranking)} stocks"]}
        except Exception as e:
            span.record_exception(e)
            raise


# --------------------------------------------------------------------------- #
# Phase 5: Red Team — adversarial review fanned out over all ranked stocks
# --------------------------------------------------------------------------- #
def red_team_orchestrator(state: AgentState) -> list[Send]:
    """Conditional edge after presenter: emit one red_team Send per ranked stock.

    Runs the reviews in parallel (same pattern as quant/qual). Each result merges
    into red_team_reports via the operator.add reducer.
    """
    sends: list[Send] = []
    for stock in state.get("final_ranking", []):
        sends.append(
            Send(
                "red_team",
                {
                    "ticker": stock.ticker,
                    "company_name": stock.company_name,
                    "quant": stock.quant,
                    "qual": stock.qual,
                },
            )
        )
    return sends


def red_team_node(payload: dict) -> dict:
    ticker = payload["ticker"]
    with _tracer.start_as_current_span("red_team") as span:
        span.set_attribute("agent.name", "red_team")
        span.set_attribute("agent.model", MODEL_REASONING)
        span.set_attribute("agent.tickers", ticker)
        span.set_attribute("agent.input", _short({"ticker": ticker, "company_name": payload["company_name"]}))
        try:
            report = red_team.review(ticker, payload["company_name"], payload["quant"], payload["qual"])
            span.set_attribute("agent.score", report.thesis_fragility)
            span.set_attribute("agent.output", _short(report.model_dump()))
            return {"red_team_reports": [{"ticker": ticker, "report": report}]}
        except Exception as e:
            span.record_exception(e)
            raise


def red_team_merge_node(state: AgentState) -> dict:
    """Attach each red-team report back onto its ranked StockScore.

    Barrier node: runs once all parallel red_team Sends complete. Rebuilds the
    ranking with the red_team field populated, preserving order.
    """
    with _tracer.start_as_current_span("red_team_merge") as span:
        span.set_attribute("agent.name", "red_team_merge")
        span.set_attribute("agent.model", "none (deterministic attach)")
        try:
            reports = {r["ticker"]: r["report"] for r in state.get("red_team_reports", [])}
            ranking = state.get("final_ranking", [])
            merged = [s.model_copy(update={"red_team": reports.get(s.ticker)}) for s in ranking]
            span.set_attribute("agent.output", _short({"reviewed": list(reports.keys())}))
            return {
                "final_ranking": merged,
                "messages": [f"red_team: reviewed {len(reports)} stocks"],
            }
        except Exception as e:
            span.record_exception(e)
            raise
