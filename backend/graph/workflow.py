"""Builds the LangGraph StateGraph for the analysis pipeline.

Graph shape:
    profiler -> personal -> stock_picker -> [research_orchestrator]
        -> (quant_analyst x N, qual_analyst x N in parallel) -> presenter
        -> [red_team_orchestrator] -> (red_team x N in parallel)
        -> red_team_merge -> END

The orchestrators are conditional edges that return Send() objects to fan out
work per ticker. quant/qual converge on the presenter; the presenter's ranking
then fans out to a parallel red-team review per stock, which a merge node folds
back into the ranking before END.
"""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from backend.graph import nodes
from backend.graph.state import AgentState


def create_workflow():
    """Construct and compile the analysis StateGraph."""
    g = StateGraph(AgentState)

    g.add_node("profiler", nodes.profiler_node)
    g.add_node("personal", nodes.personal_node)
    g.add_node("stock_picker", nodes.stock_picker_node)
    g.add_node("quant_analyst", nodes.quant_node)
    g.add_node("qual_analyst", nodes.qual_node)
    g.add_node("presenter", nodes.presenter_node)
    g.add_node("red_team", nodes.red_team_node)
    g.add_node("red_team_merge", nodes.red_team_merge_node)

    g.add_edge(START, "profiler")
    g.add_edge("profiler", "personal")
    g.add_edge("personal", "stock_picker")

    # Fan-out: stock_picker -> orchestrator -> [quant_analyst, qual_analyst] (parallel)
    g.add_conditional_edges(
        "stock_picker",
        nodes.research_orchestrator,
        ["quant_analyst", "qual_analyst"],
    )

    # Both parallel branches converge on the presenter. LangGraph waits for all
    # fan-out tasks to complete before running presenter (barrier on both edges).
    g.add_edge("quant_analyst", "presenter")
    g.add_edge("qual_analyst", "presenter")

    # Phase 5: presenter -> red-team fan-out (one review per ranked stock) ->
    # merge node folds reports back into the ranking -> END.
    g.add_conditional_edges("presenter", nodes.red_team_orchestrator, ["red_team"])
    g.add_edge("red_team", "red_team_merge")
    g.add_edge("red_team_merge", END)

    return g.compile()
