"""Build assessment report payloads from persisted TrustScore records."""

from __future__ import annotations

from app.models.models import TrustScore
from app.services.scorecard import compute_scorecard, get_score_band_label


def build_assessment_report(record: TrustScore) -> dict:
    """Serialize a TrustScore row into a full report API response."""
    breakdown = record.score_breakdown or {}
    if not breakdown.get("factors") and record.raw_data_summary:
        # Legacy rows: rebuild factor breakdown from stored summary snapshot
        rebuilt = compute_scorecard(
            {
                "phone_number": record.phone_number,
                "persona_id": record.raw_data_summary.get("persona_id"),
                "persona_label": record.raw_data_summary.get("persona_label"),
                "summary": record.raw_data_summary,
                "transactions": [],
            }
        )
        breakdown = {
            "weighted_average": rebuilt["weighted_average"],
            "factors": rebuilt["factors"],
            "features": rebuilt["features"],
            "explanation_source": "rebuilt_from_summary",
            "pipeline": "legacy",
        }
    band_id = record.score_band or "building_trust"
    score = record.score

    return {
        "assessment_id": record.id,
        "phone_number": record.phone_number,
        "score": score,
        "base_score": record.base_score or score,
        "score_band": band_id,
        "score_band_label": get_score_band_label(score, band_id),
        "message": _resolve_message(record),
        "stability_signals": record.stability_signals or [],
        "risk_signals": record.risk_signals or [],
        "tips": record.tips or [],
        "score_breakdown": breakdown,
        "raw_data_summary": record.raw_data_summary or {},
        "persona_label": (record.raw_data_summary or {}).get("persona_label"),
        "persona_id": (record.raw_data_summary or {}).get("persona_id"),
        "explanation_source": breakdown.get("explanation_source"),
        "created_at": record.created_at,
    }


def _resolve_message(record: TrustScore) -> str:
    if record.message:
        return record.message
    summary = record.raw_data_summary or {}
    persona = summary.get("persona_label", "NTC user")
    band = get_score_band_label(record.score, record.score_band)
    return f"{band} — {persona} with a trust score of {record.score}/900."
