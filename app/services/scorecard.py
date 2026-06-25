"""
Transparent rules-based Trust Score engine for NTC (new-to-credit) users.

The numeric score is computed deterministically from pre-extracted financial features.
The LLM layer (see llm_scoring.py) only generates human-readable explanations.
"""

from __future__ import annotations

from typing import Any

# Factor weights must sum to 1.0
FACTOR_WEIGHTS: dict[str, float] = {
    "income_stability": 0.25,
    "balance_cushion": 0.25,
    "savings_discipline": 0.20,
    "essential_payments": 0.15,
    "discretionary_control": 0.15,
}

SCORE_BANDS: list[tuple[int, str, str]] = [
    (750, "prime_ntc", "Prime NTC"),
    (650, "credit_ready", "Credit Ready"),
    (550, "building_trust", "Building Trust"),
    (300, "needs_improvement", "Needs Improvement"),
]

NTC_SCORE_FLOOR = 520
NTC_SCORE_CEILING = 780

SCORE_BAND_LABELS: dict[str, str] = {
    "prime_ntc": "Prime NTC",
    "credit_ready": "Credit Ready",
    "building_trust": "Building Trust",
    "needs_improvement": "Needs Improvement",
}


def get_score_band_label(score: int, band_id: str | None = None) -> str:
    """Resolve a human-readable band label from stored id or score."""
    if band_id and band_id in SCORE_BAND_LABELS:
        return SCORE_BAND_LABELS[band_id]
    for threshold, _, label in SCORE_BANDS:
        if score >= threshold:
            return label
    return "Needs Improvement"


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _score_band(score: int) -> tuple[str, str]:
    for threshold, band_id, label in SCORE_BANDS:
        if score >= threshold:
            return band_id, label
    return "needs_improvement", "Needs Improvement"


def _factor_income_stability(features: dict[str, Any]) -> dict[str, Any]:
    salary_reg = features["salary_regularity"]
    income_ratio = features["income_expense_ratio"]

    # Salary regularity is the primary signal for NTC graduates
    reg_points = salary_reg * 55
    ratio_points = _clamp(income_ratio, 0, 1.2) / 1.2 * 45
    points = int(_clamp(reg_points + ratio_points, 0, 100))

    if points >= 75:
        stability = f"Salary credits observed in {features['months_with_salary']} of {features['total_months']} months"
        risk = "Income flow is relatively stable for an NTC profile"
    elif points >= 50:
        stability = "Some recurring income credits detected in transaction history"
        risk = "Income arrives irregularly — common for gig or contract roles"
    else:
        stability = "Active UPI/bank transaction footprint despite uneven income"
        risk = f"Income instability: expenses exceed credits by ₹{features['expense_surplus']:,}"

    return {
        "score": points,
        "weight": FACTOR_WEIGHTS["income_stability"],
        "stability_detail": stability,
        "risk_detail": risk if points < 60 else None,
    }


def _factor_balance_cushion(features: dict[str, Any]) -> dict[str, Any]:
    avg_bal = features["avg_monthly_balance"]
    min_bal = features["min_month_end_balance"]

    if avg_bal >= 20_000:
        points = 95
    elif avg_bal >= 12_000:
        points = 82
    elif avg_bal >= 6_000:
        points = 68
    elif avg_bal >= 2_500:
        points = 50
    elif avg_bal >= 1_000:
        points = 35
    else:
        points = 18

    if min_bal < 2_000:
        points = max(10, points - 20)
    if min_bal == 0:
        points = max(5, points - 15)

    points = int(_clamp(points, 0, 100))

    stability = f"Average month-end balance of ₹{avg_bal:,}"
    risk = None
    if min_bal < 2_000:
        risk = f"Balance dropped to ₹{min_bal:,} at month-end — limited emergency cushion"
    elif avg_bal < 5_000:
        risk = "Average balance cushion is thin for unexpected expenses"

    return {
        "score": points,
        "weight": FACTOR_WEIGHTS["balance_cushion"],
        "stability_detail": stability,
        "risk_detail": risk,
    }


def _factor_savings_discipline(features: dict[str, Any]) -> dict[str, Any]:
    savings_rate = features["savings_rate"]
    points = int(_clamp(savings_rate * 250, 0, 100))

    if points >= 70:
        stability = f"Positive savings rate ({savings_rate:.0%} of income retained)"
        risk = None
    elif points >= 40:
        stability = "Income and expenses are roughly balanced"
        risk = "Limited surplus after monthly expenses"
    else:
        stability = "Digital transactions show active money management"
        risk = f"Spending exceeds income by ₹{features['expense_surplus']:,} over the analysis window"

    return {
        "score": points,
        "weight": FACTOR_WEIGHTS["savings_discipline"],
        "stability_detail": stability,
        "risk_detail": risk,
    }


def _factor_essential_payments(features: dict[str, Any]) -> dict[str, Any]:
    rent_count = features["rent_payments"]
    utility_count = features["utility_payments"]
    emi_count = features["emi_payments"]
    months = max(features["total_months"], 1)

    rent_ratio = rent_count / months
    utility_ratio = utility_count / months
    emi_ratio = emi_count / months

    points = int(_clamp((rent_ratio * 35) + (utility_ratio * 35) + (emi_ratio * 30), 0, 100))

    stability_parts = []
    if rent_count:
        stability_parts.append("regular rent payments")
    if utility_count:
        stability_parts.append("utility bill payments")
    if emi_count:
        stability_parts.append("EMI obligations being serviced")

    stability = (
        "Timely " + ", ".join(stability_parts)
        if stability_parts
        else "Essential bill payment pattern is still forming"
    )
    risk = None
    if rent_ratio < 0.5 and rent_count > 0:
        risk = "Rent payments are not consistently monthly"
    elif not rent_count and not utility_count:
        risk = "Few recurring essential bill payments detected"

    return {
        "score": points,
        "weight": FACTOR_WEIGHTS["essential_payments"],
        "stability_detail": stability,
        "risk_detail": risk if points < 55 else None,
    }


def _factor_discretionary_control(features: dict[str, Any]) -> dict[str, Any]:
    ratio = features["discretionary_ratio"]

    if ratio <= 0.15:
        points = 92
    elif ratio <= 0.22:
        points = 78
    elif ratio <= 0.30:
        points = 62
    elif ratio <= 0.40:
        points = 45
    else:
        points = 28

    points = int(_clamp(points, 0, 100))

    stability = f"Discretionary spend is {ratio:.0%} of total outflows"
    risk = None
    if ratio > 0.30:
        risk = "High share of spending on food delivery, shopping, and transfers"
    elif ratio > 0.22:
        risk = "Moderate discretionary spending may squeeze month-end savings"

    return {
        "score": points,
        "weight": FACTOR_WEIGHTS["discretionary_control"],
        "stability_detail": stability,
        "risk_detail": risk if points < 65 else None,
    }


def extract_features(transaction_data: dict[str, Any]) -> dict[str, Any]:
    """Derive scoring features from mock transaction bundle."""
    summary = transaction_data.get("summary") or {}
    transactions = transaction_data.get("transactions") or []

    credits = summary.get("total_credits") or sum(
        t["amount"] for t in transactions if t.get("type") == "credit"
    )
    debits = summary.get("total_debits") or sum(
        t["amount"] for t in transactions if t.get("type") == "debit"
    )
    expense_surplus = max(0, debits - credits)

    return {
        "persona_id": transaction_data.get("persona_id") or summary.get("persona_id"),
        "persona_label": transaction_data.get("persona_label") or summary.get("persona_label"),
        "avg_monthly_balance": summary.get("avg_monthly_balance", 0),
        "min_month_end_balance": summary.get("min_month_end_balance", 0),
        "max_month_end_balance": summary.get("max_month_end_balance", 0),
        "salary_regularity": summary.get("salary_regularity", 0.0),
        "months_with_salary": summary.get("months_with_salary", 0),
        "total_months": summary.get("total_months", 1),
        "savings_rate": summary.get("savings_rate", 0.0),
        "discretionary_ratio": summary.get("discretionary_ratio", 0.0),
        "discretionary_spend": summary.get("discretionary_spend", 0),
        "essential_spend": summary.get("essential_spend", 0),
        "total_credits": credits,
        "total_debits": debits,
        "expense_surplus": expense_surplus,
        "income_expense_ratio": credits / debits if debits else 1.0,
        "rent_payments": sum(1 for t in transactions if t.get("category") == "rent"),
        "utility_payments": sum(1 for t in transactions if t.get("category") == "utilities"),
        "emi_payments": sum(1 for t in transactions if t.get("category") == "emi"),
        "salary_credits_count": summary.get("salary_credits_count", 0),
    }


def compute_scorecard(transaction_data: dict[str, Any]) -> dict[str, Any]:
    """
    Compute the authoritative Trust Score from weighted factor sub-scores.

    Returns base_score (300–900), score_band, per-factor breakdown, and raw features.
    """
    features = extract_features(transaction_data)

    raw_factors = {
        "income_stability": _factor_income_stability(features),
        "balance_cushion": _factor_balance_cushion(features),
        "savings_discipline": _factor_savings_discipline(features),
        "essential_payments": _factor_essential_payments(features),
        "discretionary_control": _factor_discretionary_control(features),
    }

    factors: dict[str, Any] = {}
    weighted_total = 0.0

    for name, factor in raw_factors.items():
        contribution = factor["score"] * factor["weight"]
        weighted_total += contribution
        factors[name] = {
            **factor,
            "weighted_contribution": round(contribution, 1),
            "label": name.replace("_", " ").title(),
        }

    # Map 0–100 weighted average to 300–900 scale
    raw_score = 300 + (weighted_total / 100) * 600
    base_score = int(round(_clamp(raw_score, 300, 900)))

    # NTC calibration — most fresh graduates land in 520–780
    if weighted_total >= 95:
        base_score = min(820, base_score)
    else:
        base_score = min(NTC_SCORE_CEILING, base_score)
    if weighted_total > 20:
        base_score = max(NTC_SCORE_FLOOR, base_score)

    band_id, band_label = _score_band(base_score)

    return {
        "base_score": base_score,
        "score_band": band_id,
        "score_band_label": band_label,
        "weighted_average": round(weighted_total, 1),
        "factors": factors,
        "features": features,
    }
