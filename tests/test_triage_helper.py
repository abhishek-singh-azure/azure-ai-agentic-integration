import json

from triage_helper import evaluate_replay_eligibility, main_handler, redact_sensitive_fields


def test_redact_sensitive_fields():

    raw = "Timeout for user john.doe@example.com phone 555-123-4567"

    cleaned = redact_sensitive_fields(raw)

    assert "john.doe@example.com" not in cleaned

    assert "555-123-4567" not in cleaned

    assert "[REDACTED_EMAIL]" in cleaned

    assert "[REDACTED_PHONE]" in cleaned


def test_transient_error_allows_single_replay():

    result = evaluate_replay_eligibility(

        http_status=503,

        dead_letter_reason="ServiceUnavailable",

        replay_count=0,

    )

    assert result["eligibleForAutoReplay"] is True

    assert result["recommendedAction"] == "REPLAY_ONCE"


def test_replay_limit_blocks_second_replay():

    result = evaluate_replay_eligibility(

        http_status=503,

        dead_letter_reason="ServiceUnavailable",

        replay_count=1,

    )

    assert result["eligibleForAutoReplay"] is False

    assert result["recommendedAction"] == "ESCALATE"


def test_validation_error_escalates_immediately():

    result = evaluate_replay_eligibility(

        http_status=400,

        dead_letter_reason="InvalidPayload",

        replay_count=0,

    )

    assert result["eligibleForAutoReplay"] is False

    assert result["recommendedAction"] == "ESCALATE"


def test_main_handler_returns_valid_json():

    payload = {

        "correlationId": "corr-1001",

        "httpStatus": 429,

        "deadLetterReason": "TooManyRequests",

        "replayCount": 0,

        "errorDescription": "Rate limit hit for admin@company.com",

    }

    output = json.loads(main_handler(payload))

    assert output["correlationId"] == "corr-1001"

    assert "[REDACTED_EMAIL]" in output["sanitizedError"]

    assert output["guardrailDecision"]["recommendedAction"] == "REPLAY_ONCE"
 
