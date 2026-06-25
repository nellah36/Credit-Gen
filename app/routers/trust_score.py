import json
import logging
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from fastapi.responses import PlainTextResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db
from app.models.models import TrustScore, User
from app.schemas.schemas import (
    AssessmentReportResponse,
    PersonaPreviewResponse,
    ScoreHistoryResponse,
    TrustScoreResponse,
)
from app.services.gupshup_messaging import send_whatsapp_text
from app.services.history_service import build_score_history
from app.services.llm_scoring import generate_trust_score
from app.services.report_service import build_assessment_report
from app.utils.gupshup_parser import parse_inbound_message
from app.utils.mock_data import generate_mock_transactions, get_persona_preview, normalize_phone

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["trust-score"])

SCORE_KEYWORDS = ("score", "trust", "check", "hi", "hello", "hey")

# Empty 200 — Gupshup expects fast ack with no body
WEBHOOK_ACK = Response(status_code=200, content=b"")


def create_trust_score_for_phone(phone_number: str, db: Session) -> TrustScoreResponse:
    """Core scoring logic (HTTP + WhatsApp)."""
    phone_number = normalize_phone(phone_number) or phone_number.strip()

    user = db.query(User).filter(User.phone_number == phone_number).first()
    if not user:
        user = User(phone_number=phone_number, consent_given="yes")
        db.add(user)
        db.commit()
        db.refresh(user)

    prior_count = (
        db.query(TrustScore).filter(TrustScore.phone_number == phone_number).count()
    )
    assessment_salt = f"{phone_number}-v{prior_count + 1}-{int(datetime.now().timestamp() * 1000)}"
    mock_data = generate_mock_transactions(phone_number, assessment_salt=assessment_salt)
    score_result = generate_trust_score(mock_data)

    record = TrustScore(
        user_id=user.id,
        phone_number=phone_number,
        score=score_result["score"],
        base_score=score_result["base_score"],
        score_band=score_result["score_band"],
        score_breakdown=score_result["score_breakdown"],
        message=score_result["message"],
        stability_signals=score_result["stability_signals"],
        risk_signals=score_result["risk_signals"],
        tips=score_result["tips"],
        raw_data_summary=mock_data["summary"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return TrustScoreResponse(
        assessment_id=record.id,
        score=score_result["score"],
        base_score=score_result["base_score"],
        score_band=score_result["score_band"],
        score_band_label=score_result["score_band_label"],
        score_breakdown=score_result["score_breakdown"],
        message=score_result["message"],
        stability_signals=score_result["stability_signals"],
        risk_signals=score_result["risk_signals"],
        tips=score_result["tips"],
        timestamp=record.created_at or datetime.now(),
    )


def _format_score_reply(score: TrustScoreResponse) -> str:
    strengths = "\n".join(f"• {s}" for s in score.stability_signals[:3])
    tips = "\n".join(f"• {t}" for t in score.tips[:3])
    return (
        f"✅ *Your Trust Score*\n\n{score.message}\n\n"
        f"💪 *Key Strengths:*\n{strengths}\n\n"
        f"💡 *Tips to Improve:*\n{tips}"
    )


def _process_whatsapp_message(phone: str, user_message: str) -> None:
    """Background worker: score + reply via Gupshup Send API."""
    db = SessionLocal()
    try:
        text = user_message.lower().strip()
        logger.info("Processing WhatsApp message from %s: %r", phone, text)

        if any(word in text for word in SCORE_KEYWORDS):
            score = create_trust_score_for_phone(phone, db)
            reply = _format_score_reply(score)
        else:
            reply = (
                "👋 Hi! Welcome to *Credit-Gen*.\n\n"
                "Reply with *score* or *check score* to get your Trust Score."
            )

        result = send_whatsapp_text(phone, reply)
        if not result.get("ok"):
            logger.error("Failed to send WhatsApp reply: %s", result)
    except Exception:
        logger.exception("WhatsApp handler failed for %s", phone)
        send_whatsapp_text(
            phone,
            "Sorry, something went wrong while generating your score. Please try again.",
        )
    finally:
        db.close()


@router.get("/persona/{phone_number}", response_model=PersonaPreviewResponse)
async def get_persona(phone_number: str):
    """
    Preview the deterministic NTC persona and summary metrics for a phone number.

    Useful for demos: the same number always maps to the same spending profile.
    """
    return get_persona_preview(phone_number)


@router.get("/report/{assessment_id}", response_model=AssessmentReportResponse)
async def get_assessment_report(assessment_id: int, db: Session = Depends(get_db)):
    """Fetch a full trust score assessment report by database id."""
    record = db.query(TrustScore).filter(TrustScore.id == assessment_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Assessment not found")
    return build_assessment_report(record)


@router.get("/generate-score")
async def generate_score(phone_number: str, db: Session = Depends(get_db)):
    """Generate Trust Score (browser-friendly GET)."""
    return create_trust_score_for_phone(phone_number, db)


@router.get("/history/{phone_number}", response_model=ScoreHistoryResponse)
async def get_score_history(
    phone_number: str,
    limit: int = 10,
    db: Session = Depends(get_db),
):
    """Return score history with trend summary and chart-ready data."""
    limit = max(1, min(limit, 20))
    raw = phone_number.strip()
    normalized = normalize_phone(raw)
    suffix = normalized[-10:] if len(normalized) >= 10 else normalized

    filters = [
        TrustScore.phone_number == raw,
        TrustScore.phone_number == normalized,
    ]
    if suffix:
        filters.append(TrustScore.phone_number.like(f"%{suffix}"))

    scores = (
        db.query(TrustScore)
        .filter(or_(*filters))
        .order_by(TrustScore.created_at.desc())
        .limit(limit)
        .all()
    )
    return build_score_history(normalized or raw, scores)


@router.get("/webhook")
async def gupshup_webhook_verify(request: Request):
    """Meta hub.challenge verification + health check."""
    params = request.query_params
    if params.get("hub.mode") == "subscribe" and params.get("hub.challenge"):
        logger.info("Webhook verification challenge received")
        return PlainTextResponse(params["hub.challenge"])
    return {"status": "webhook_ok", "endpoint": "POST /api/webhook"}


@router.post("/webhook")
async def gupshup_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Inbound Gupshup webhook.

    1. Parse body once, return empty 200 immediately (< 1s)
    2. Process score + send reply in background via Gupshup API
    """
    raw_body = await request.body()
    logger.info("Webhook POST received (%s bytes)", len(raw_body))

    if not raw_body:
        return WEBHOOK_ACK

    try:
        payload = json.loads(raw_body)
    except json.JSONDecodeError:
        logger.warning("Webhook non-JSON body: %s", raw_body[:500])
        return WEBHOOK_ACK

    logger.debug("Webhook payload: %s", payload)

    parsed = parse_inbound_message(payload)
    if not parsed:
        logger.info("Webhook event ignored (not a user text message)")
        return WEBHOOK_ACK

    logger.info(
        "Parsed inbound (%s): %s -> %r",
        parsed["format"],
        parsed["phone"],
        parsed["text"],
    )

    background_tasks.add_task(_process_whatsapp_message, parsed["phone"], parsed["text"])
    return WEBHOOK_ACK
