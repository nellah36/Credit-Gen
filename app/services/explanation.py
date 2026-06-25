"""LLM and procedural explanation generation for trust scores."""

from __future__ import annotations

import json
import logging
import re

from langchain_core.output_parsers import JsonOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import settings
from app.prompts.scoring_prompts import get_explanation_prompt

logger = logging.getLogger(__name__)

llm = ChatGoogleGenerativeAI(
    model="gemini-1.5-flash",
    google_api_key=settings.GEMINI_API_KEY,
    temperature=0.3,
)


def uses_llm() -> bool:
    key = settings.GEMINI_API_KEY
    return bool(key) and key != "your_gemini_api_key_here"


def parse_llm_json(content: str) -> dict:
    """Extract JSON from LLM response, tolerating optional markdown fences."""
    text = content.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return JsonOutputParser().parse(text)


def generate_procedural_explanation(scorecard: dict) -> dict:
    """Template-based explanation when LLM is unavailable or fails."""
    factors = scorecard["factors"]
    features = scorecard["features"]
    score = scorecard["base_score"]
    band = scorecard["score_band_label"]
    persona = features.get("persona_label") or "NTC user"

    stability_signals: list[str] = []
    risk_signals: list[str] = []

    for factor in factors.values():
        if factor["score"] >= 65 and factor.get("stability_detail"):
            stability_signals.append(factor["stability_detail"])
        if factor["score"] < 55 and factor.get("risk_detail"):
            risk_signals.append(factor["risk_detail"])

    if not stability_signals:
        stability_signals.append("Active digital transaction footprint across UPI and bank channels")
    if not risk_signals:
        risk_signals.append("Some spending patterns could be optimized to build a stronger credit profile")

    stability_signals = list(dict.fromkeys(stability_signals))[:5]
    risk_signals = list(dict.fromkeys(risk_signals))[:4]

    tips: list[str] = []
    if features.get("avg_monthly_balance", 0) < 8_000:
        tips.append("Build a month-end balance cushion of at least ₹8,000 for emergencies")
    if features.get("salary_regularity", 0) < 0.75:
        tips.append("Stabilize income flow — prioritize regular salary or recurring client payouts")
    if features.get("discretionary_ratio", 0) > 0.25:
        tips.append("Cap discretionary spending (food delivery, shopping) to 20% of monthly outflows")
    if features.get("savings_rate", 0) < 0.1:
        tips.append("Automate a savings transfer of 10% on each salary credit day")
    if not tips:
        tips.append("Maintain current payment discipline and review your score monthly")

    return {
        "financial_personality": (
            f"{band} — {persona} with a computed trust score of {score}/900 based on "
            f"transaction behavior analysis."
        ),
        "stability_signals": stability_signals,
        "risk_signals": risk_signals,
        "tips": tips[:4],
    }


def generate_llm_explanation(scorecard: dict, transaction_data: dict) -> dict:
    """Call Gemini to produce narrative explanation for a pre-computed score."""
    prompt = get_explanation_prompt(scorecard, transaction_data)
    response = llm.invoke(prompt)
    return parse_llm_json(response.content.strip())
