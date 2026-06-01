"""Parse inbound Gupshup webhooks (v2 callback + Meta Cloud API v3 passthrough)."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def parse_inbound_message(payload: dict[str, Any]) -> dict[str, Any] | None:
    """
    Normalize an inbound user text message.

    Returns:
        {"phone": str, "text": str, "format": str} or None if not a user text event.
    """
    if not payload:
        return None

    if payload.get("object") == "whatsapp_business_account" and payload.get("entry"):
        return _parse_meta_v3(payload)

    if payload.get("type") == "message" and isinstance(payload.get("payload"), dict):
        return _parse_gupshup_v2(payload)

    if payload.get("type") == "text" and payload.get("from"):
        return {
            "phone": _normalize_phone(str(payload["from"])),
            "text": (payload.get("payload") or {}).get("text", ""),
            "format": "flat_legacy",
        }

    if payload.get("type") in ("sandbox-start", "user-event"):
        logger.info("Ignoring Gupshup system event: %s", payload.get("type"))
        return None

    logger.debug("Unrecognized webhook payload keys: %s", list(payload.keys()))
    return None


def _normalize_phone(phone: str) -> str:
    return phone.replace("whatsapp:", "").strip()


def _parse_meta_v3(payload: dict[str, Any]) -> dict[str, Any] | None:
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value") or {}
            if value.get("statuses") and not value.get("messages"):
                continue
            for message in value.get("messages", []):
                if message.get("type") != "text":
                    continue
                phone = _normalize_phone(str(message.get("from", "")))
                text = (message.get("text") or {}).get("body", "")
                if phone:
                    return {"phone": phone, "text": text, "format": "meta_v3"}
    return None


def _parse_gupshup_v2(payload: dict[str, Any]) -> dict[str, Any] | None:
    inner = payload["payload"]
    if inner.get("type") != "text":
        return None

    phone = inner.get("source") or (inner.get("sender") or {}).get("phone", "")
    phone = _normalize_phone(str(phone))
    text = (inner.get("payload") or {}).get("text", "")

    if not phone:
        return None

    return {"phone": phone, "text": text or "", "format": "gupshup_v2"}
