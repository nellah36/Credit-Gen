"""
LangGraph multi-step Trust Score pipeline.

Steps: extract_features → compute_score → generate_explanation → validate_explanation
"""

from __future__ import annotations

import logging
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from app.services.explanation import (
    generate_llm_explanation,
    generate_procedural_explanation,
    uses_llm,
)
from app.services.scorecard import compute_scorecard, extract_features

logger = logging.getLogger(__name__)

PIPELINE_STEPS = (
    "extract_features",
    "compute_score",
    "generate_explanation",
    "validate_explanation",
)


class ScoringState(TypedDict, total=False):
    transaction_data: dict[str, Any]
    features: dict[str, Any]
    scorecard: dict[str, Any]
    explanation: dict[str, Any]
    explanation_source: str
    validation_notes: list[str]
    result: dict[str, Any]


def _extract_features_node(state: ScoringState) -> dict[str, Any]:
    features = extract_features(state["transaction_data"])
    return {"features": features}


def _compute_score_node(state: ScoringState) -> dict[str, Any]:
    scorecard = compute_scorecard(state["transaction_data"])
    return {"scorecard": scorecard}


def _generate_explanation_node(state: ScoringState) -> dict[str, Any]:
    scorecard = state["scorecard"]
    transaction_data = state["transaction_data"]

    if uses_llm():
        try:
            explanation = generate_llm_explanation(scorecard, transaction_data)
            return {"explanation": explanation, "explanation_source": "llm"}
        except Exception as exc:
            logger.warning("LangGraph LLM explanation failed: %s", exc)
            return {
                "explanation": generate_procedural_explanation(scorecard),
                "explanation_source": "procedural_fallback",
            }

    return {
        "explanation": generate_procedural_explanation(scorecard),
        "explanation_source": "procedural",
    }


def _validate_explanation_node(state: ScoringState) -> dict[str, Any]:
    """Light guardrails — ensure explanation structure is usable."""
    scorecard = state["scorecard"]
    explanation = dict(state.get("explanation") or {})
    notes: list[str] = []

    required_lists = ("stability_signals", "risk_signals", "tips")
    for key in required_lists:
        values = explanation.get(key)
        if not isinstance(values, list) or not values:
            fallback = generate_procedural_explanation(scorecard)
            explanation[key] = fallback[key]
            notes.append(f"filled_missing_{key}")

    if not explanation.get("financial_personality"):
        explanation["financial_personality"] = (
            f"{scorecard['score_band_label']} profile with score {scorecard['base_score']}/900."
        )
        notes.append("filled_missing_personality")

    # Strip any score the LLM might have hallucinated — rules engine is authoritative
    explanation.pop("score", None)

    base_score = scorecard["base_score"]
    result = {
        "score": base_score,
        "base_score": base_score,
        "score_band": scorecard["score_band"],
        "score_band_label": scorecard["score_band_label"],
        "score_breakdown": {
            "weighted_average": scorecard["weighted_average"],
            "factors": scorecard["factors"],
            "features": scorecard["features"],
            "explanation_source": state.get("explanation_source", "procedural"),
            "pipeline": "langgraph",
            "pipeline_steps": list(PIPELINE_STEPS),
            "validation_notes": notes,
        },
        "message": explanation.get(
            "financial_personality",
            f"Trust score {base_score}/900 — {scorecard['score_band_label']} profile.",
        ),
        "stability_signals": explanation.get("stability_signals", []),
        "risk_signals": explanation.get("risk_signals", []),
        "tips": explanation.get("tips", []),
    }

    return {
        "explanation": explanation,
        "validation_notes": notes,
        "result": result,
    }


def build_scoring_graph():
    """Compile the LangGraph scoring workflow."""
    graph = StateGraph(ScoringState)
    graph.add_node("extract_features", _extract_features_node)
    graph.add_node("compute_score", _compute_score_node)
    graph.add_node("generate_explanation", _generate_explanation_node)
    graph.add_node("validate_explanation", _validate_explanation_node)

    graph.set_entry_point("extract_features")
    graph.add_edge("extract_features", "compute_score")
    graph.add_edge("compute_score", "generate_explanation")
    graph.add_edge("generate_explanation", "validate_explanation")
    graph.add_edge("validate_explanation", END)

    return graph.compile()


_scoring_graph = None


def run_scoring_pipeline(transaction_data: dict[str, Any]) -> dict[str, Any]:
    """Execute the LangGraph pipeline and return the final trust score payload."""
    global _scoring_graph
    if _scoring_graph is None:
        _scoring_graph = build_scoring_graph()

    final_state = _scoring_graph.invoke({"transaction_data": transaction_data})
    result = final_state.get("result")
    if not result:
        # Hard fallback if graph state is incomplete
        scorecard = compute_scorecard(transaction_data)
        explanation = generate_procedural_explanation(scorecard)
        return {
            "score": scorecard["base_score"],
            "base_score": scorecard["base_score"],
            "score_band": scorecard["score_band"],
            "score_band_label": scorecard["score_band_label"],
            "score_breakdown": {
                "weighted_average": scorecard["weighted_average"],
                "factors": scorecard["factors"],
                "features": scorecard["features"],
                "explanation_source": "procedural_emergency",
                "pipeline": "langgraph",
            },
            "message": explanation["financial_personality"],
            "stability_signals": explanation["stability_signals"],
            "risk_signals": explanation["risk_signals"],
            "tips": explanation["tips"],
        }
    return result
