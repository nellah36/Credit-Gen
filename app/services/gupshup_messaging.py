"""Send outbound WhatsApp messages via Gupshup Send Message API."""

from __future__ import annotations

import json
import logging
import ssl
import urllib.error
import urllib.parse
import urllib.request

from app.config import settings

logger = logging.getLogger(__name__)

GUPSHUP_MSG_URL = "https://api.gupshup.io/wa/api/v1/msg"


def _validate_config() -> str | None:
    if not settings.GUPSHUP_API_KEY:
        return "GUPSHUP_API_KEY is not set"
    if not settings.GUPSHUP_SOURCE_NUMBER:
        return "GUPSHUP_SOURCE_NUMBER is not set"
    if not settings.GUPSHUP_APP_NAME:
        return "GUPSHUP_APP_NAME is not set"
    return None


def send_whatsapp_text(destination: str, text: str) -> dict:
    """
    Send a session text message to a WhatsApp user.

    Docs: https://docs.gupshup.io/reference/session-text-message
    """
    config_error = _validate_config()
    if config_error:
        logger.error(config_error)
        return {"ok": False, "error": config_error}

    destination = destination.replace("whatsapp:", "").strip()
    message_json = json.dumps({"type": "text", "text": text})

    form_body = urllib.parse.urlencode(
        {
            "channel": "whatsapp",
            "source": settings.GUPSHUP_SOURCE_NUMBER,
            "destination": destination,
            "src.name": settings.GUPSHUP_APP_NAME,
            "message": message_json,
        }
    ).encode("utf-8")

    request = urllib.request.Request(
        GUPSHUP_MSG_URL,
        data=form_body,
        headers={
            "apikey": settings.GUPSHUP_API_KEY,
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )

    # Use default SSL context (respects Windows cert store)
    context = ssl.create_default_context()

    try:
        with urllib.request.urlopen(request, timeout=30, context=context) as response:
            body = response.read().decode("utf-8")
            logger.info("Gupshup message sent to %s: %s", destination, body)
            return {"ok": True, "response": body}
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        logger.error("Gupshup HTTP %s: %s", exc.code, err_body)
        return {"ok": False, "status": exc.code, "error": err_body}
    except Exception as exc:
        logger.exception("Gupshup send failed")
        return {"ok": False, "error": str(exc)}
