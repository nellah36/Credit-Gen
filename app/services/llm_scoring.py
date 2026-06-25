"""
Hybrid Trust Score service: LangGraph pipeline + rules engine + LLM explanation.
"""

from __future__ import annotations

import logging

from app.graphs.scoring_graph import run_scoring_pipeline

logger = logging.getLogger(__name__)


def generate_trust_score(transaction_data: dict) -> dict:
    """
    Generate a Trust Score via the LangGraph multi-step pipeline.

    1. extract_features — derive metrics from transactions
    2. compute_score — rules engine produces authoritative score
    3. generate_explanation — LLM or procedural narrative
    4. validate_explanation — structure guardrails
    """
    logger.info(
        "Running LangGraph scoring pipeline for persona=%s",
        transaction_data.get("persona_id"),
    )
    return run_scoring_pipeline(transaction_data)
