import json

EXPLANATION_PROMPT = """
You are an expert credit risk officer for India's leading fintech platform specializing in
fresh graduates and new-to-credit (NTC) individuals.

IMPORTANT: The Trust Score has ALREADY been calculated by our rules engine. You must NOT
change, recalculate, or mention a different score. Your job is ONLY to explain the
pre-computed result in clear, empathetic language for a young Indian user.

Pre-computed Score: {base_score}/900
Score Band: {score_band_label}
Persona Archetype: {persona_label}

Computed Factor Breakdown (each factor is scored 0–100 internally):
{factor_breakdown}

Key Financial Metrics:
{financial_metrics}

Recent Transactions (sample):
{recent_transactions}

Rules for your response:
1. Reference ONLY facts supported by the metrics and factor breakdown above.
2. Do NOT invent bounced cheques, loan defaults, or credit history — this user is NTC.
3. Do NOT output a "score" field — the score is already fixed at {base_score}.
4. Write stability_signals that reflect strong factors (score >= 65).
5. Write risk_signals that reflect weak factors (score < 55) or metrics flagged in the data.
6. Tips must be actionable and specific to the weaknesses shown in the data.
7. financial_personality must be exactly one sentence summarizing their money habits.

Return ONLY valid JSON in this exact format (no markdown, no extra text):
{{
  "financial_personality": "One sentence describing their financial behavior.",
  "stability_signals": [
    "Signal 1 derived from the data",
    "Signal 2 derived from the data",
    "Signal 3 derived from the data",
    "Signal 4 derived from the data"
  ],
  "risk_signals": [
    "Risk 1 derived from the data",
    "Risk 2 derived from the data"
  ],
  "tips": [
    "Actionable tip 1",
    "Actionable tip 2",
    "Actionable tip 3"
  ]
}}
"""


def get_explanation_prompt(
    scorecard: dict,
    transaction_data: dict,
    recent_transaction_limit: int = 15,
) -> str:
    """Build an explanation-only prompt — the LLM must not compute the score."""
    features = scorecard.get("features", {})
    factors = scorecard.get("factors", {})

    factor_lines = []
    for name, factor in factors.items():
        factor_lines.append(
            f"- {factor.get('label', name)}: {factor['score']}/100 "
            f"(weight {int(factor['weight'] * 100)}%) — {factor.get('stability_detail', '')}"
        )

    financial_metrics = {
        "avg_monthly_balance": features.get("avg_monthly_balance"),
        "min_month_end_balance": features.get("min_month_end_balance"),
        "salary_regularity": features.get("salary_regularity"),
        "savings_rate": features.get("savings_rate"),
        "discretionary_ratio": features.get("discretionary_ratio"),
        "total_credits": features.get("total_credits"),
        "total_debits": features.get("total_debits"),
        "months_with_salary": features.get("months_with_salary"),
        "total_months": features.get("total_months"),
    }

    recent = (transaction_data.get("transactions") or [])[:recent_transaction_limit]

    return EXPLANATION_PROMPT.format(
        base_score=scorecard["base_score"],
        score_band_label=scorecard["score_band_label"],
        persona_label=features.get("persona_label") or "NTC User",
        factor_breakdown="\n".join(factor_lines),
        financial_metrics=json.dumps(financial_metrics, indent=2),
        recent_transactions=json.dumps(recent, indent=2),
    )
