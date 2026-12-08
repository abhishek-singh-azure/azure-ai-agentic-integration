import json

import logging

import re

from typing import Any, Dict

# PII redaction patterns applied before passing error snippets to an LLM

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")

PHONE_REGEX = re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b")

TRANSIENT_STATUS_CODES = {408, 429, 500, 502, 503, 504}


def redact_sensitive_fields(text: str) -> str:

    """Sanitizes common PII before passing error descriptions to an AI agent."""

    sanitized = EMAIL_REGEX.sub("[REDACTED_EMAIL]", text)

    sanitized = PHONE_REGEX.sub("[REDACTED_PHONE]", sanitized)

    return sanitized


def evaluate_replay_eligibility(

    http_status: int | None,

    dead_letter_reason: str,

    replay_count: int = 0,

    max_replays: int = 1,

) -> Dict[str, Any]:

    """

    Deterministic guardrail tool invoked by the AI agent before taking action.

    Prevents infinite replay loops and stops auto-replays on bad payloads.

    """

    if replay_count >= max_replays:

        return {

            "eligibleForAutoReplay": False,

            "recommendedAction": "ESCALATE",

            "reason": f"Replay limit ({max_replays}) already reached.",

        }

    if http_status in TRANSIENT_STATUS_CODES or "Timeout" in dead_letter_reason:

        return {

            "eligibleForAutoReplay": True,

            "recommendedAction": "REPLAY_ONCE",

            "reason": f"Transient failure detected (HTTP {http_status} / {dead_letter_reason}).",

        }

    return {

        "eligibleForAutoReplay": False,

        "recommendedAction": "ESCALATE",

        "reason": "Non-transient or validation failure requires engineering review.",

    }


def main_handler(event_payload: Dict[str, Any]) -> str:

    """Entry point callable from an Azure Function HTTP trigger or MCP tool."""
logging.info("Evaluating DLQ event for safe AI agent triage.")

    raw_error = str(event_payload.get("errorDescription", ""))

    decision = evaluate_replay_eligibility(

        http_status=event_payload.get("httpStatus"),

        dead_letter_reason=str(event_payload.get("deadLetterReason", "")),

        replay_count=int(event_payload.get("replayCount", 0)),

    )

    response = {

        "correlationId": event_payload.get("correlationId", "unknown"),

        "sanitizedError": redact_sensitive_fields(raw_error),

        "guardrailDecision": decision,

    }

    return json.dumps(response, indent=2)
