"""Build structured score history responses with trend stats and chart data."""

from __future__ import annotations

from app.models.models import TrustScore
from app.services.scorecard import get_score_band_label
from app.utils.mock_data import normalize_phone


def _phone_candidates(phone_number: str) -> set[str]:
    """Match history across raw and normalized phone formats."""
    raw = phone_number.strip()
    normalized = normalize_phone(raw)
    return {p for p in (raw, normalized) if p}


def _trend_label(delta: int | None) -> str:
    if delta is None:
        return "insufficient_data"
    if delta > 0:
        return "improving"
    if delta < 0:
        return "declining"
    return "stable"


def build_score_history(phone_number: str, records: list[TrustScore]) -> dict:
    """
    Transform TrustScore rows into a chart-ready history payload.

    Records should be ordered newest-first. Chart data is returned oldest-first.
    """
    display_phone = normalize_phone(phone_number) or phone_number.strip()

    if not records:
        return {
            "phone_number": display_phone,
            "summary": {
                "phone_number": display_phone,
                "total_assessments": 0,
                "latest_score": None,
                "previous_score": None,
                "delta_since_previous": None,
                "highest_score": None,
                "lowest_score": None,
                "average_score": None,
                "trend": "insufficient_data",
            },
            "chart_data": [],
            "assessments": [],
        }

    score_values = [r.score for r in records]
    latest = records[0]
    previous = records[1] if len(records) > 1 else None
    delta_since_previous = latest.score - previous.score if previous else None

    summary = {
        "phone_number": display_phone,
        "total_assessments": len(records),
        "latest_score": latest.score,
        "previous_score": previous.score if previous else None,
        "delta_since_previous": delta_since_previous,
        "highest_score": max(score_values),
        "lowest_score": min(score_values),
        "average_score": round(sum(score_values) / len(score_values), 1),
        "trend": _trend_label(delta_since_previous),
    }

    # Chart: chronological (oldest → newest)
    chronological = list(reversed(records))
    chart_data = []
    for record in chronological:
        created = record.created_at
        label = created.strftime("%d %b") if created else "—"
        chart_data.append(
            {
                "label": label,
                "score": record.score,
                "assessment_id": record.id,
                "created_at": created,
            }
        )

    assessments = []
    for idx, record in enumerate(records):
        older = records[idx + 1] if idx + 1 < len(records) else None
        delta = record.score - older.score if older else None

        assessments.append(
            {
                "assessment_id": record.id,
                "score": record.score,
                "score_band": record.score_band,
                "score_band_label": get_score_band_label(record.score, record.score_band),
                "message": record.message,
                "delta": delta,
                "stability_signals": record.stability_signals or [],
                "risk_signals": record.risk_signals or [],
                "tips": record.tips or [],
                "created_at": record.created_at,
            }
        )

    return {
        "phone_number": display_phone,
        "summary": summary,
        "chart_data": chart_data,
        "assessments": assessments,
    }
