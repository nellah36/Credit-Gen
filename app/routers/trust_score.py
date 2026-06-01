import json
import logging
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db
from app.models.models import TrustScore, User
from app.schemas.schemas import TrustScoreResponse
from app.services.gupshup_messaging import send_whatsapp_text
from app.services.llm_scoring import generate_trust_score
from app.utils.gupshup_parser import parse_inbound_message
from app.utils.mock_data import generate_mock_transactions

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["trust-score"])

SCORE_KEYWORDS = ("score", "trust", "check", "hi", "hello", "hey")

# Empty 200 — Gupshup expects fast ack with no body
WEBHOOK_ACK = Response(status_code=200, content=b"")


def create_trust_score_for_phone(phone_number: str, db: Session) -> TrustScoreResponse:
    """Core scoring logic (HTTP + WhatsApp)."""
    user = db.query(User).filter(User.phone_number == phone_number).first()
    if not user:
        user = User(phone_number=phone_number, consent_given="yes")
        db.add(user)
        db.commit()
        db.refresh(user)

    mock_data = generate_mock_transactions(phone_number)
    score_result = generate_trust_score(mock_data)

    record = TrustScore(
        user_id=user.id,
        phone_number=phone_number,
        score=score_result["score"],
        stability_signals=score_result["stability_signals"],
        risk_signals=score_result["risk_signals"],
        tips=score_result["tips"],
        raw_data_summary=mock_data["summary"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return TrustScoreResponse(
        score=score_result["score"],
        message=f"Your Trust Score is {score_result['score']}/900",
        stability_signals=score_result["stability_signals"],
        risk_signals=score_result["risk_signals"],
        tips=score_result["tips"],
        timestamp=datetime.now(),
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


@router.get("/generate-score")
async def generate_score(phone_number: str, db: Session = Depends(get_db)):
    """Generate Trust Score (browser-friendly GET)."""
    return create_trust_score_for_phone(phone_number, db)


@router.get("/history/{phone_number}")
async def get_score_history(phone_number: str, db: Session = Depends(get_db)):
    scores = (
        db.query(TrustScore)
        .filter(TrustScore.phone_number == phone_number)
        .order_by(TrustScore.created_at.desc())
        .limit(5)
        .all()
    )
    return scores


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
