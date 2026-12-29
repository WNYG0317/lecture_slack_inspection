"""Submit allowlisted terminal outcomes after the existing inspection flow."""
import json
import logging
import math

import boto3
from botocore.config import Config

logger = logging.getLogger(__name__)


def submit_history(function_name, inspect_event, event_id, result, chat_model):
    if not all(isinstance(v, str) and v and len(v) <= 200 for v in
               (function_name, event_id, inspect_event.team_id, inspect_event.channel_id, inspect_event.message_ts)):
        logger.warning("history_submit_missing_identity")
        return False
    if result.status not in ("violation", "non_violation", "error"):
        logger.warning("history_submit_no_terminal_result")
        return False
    payload = {
        "event_id": event_id, "team_id": inspect_event.team_id,
        "channel_id": inspect_event.channel_id, "message_ts": inspect_event.message_ts,
        "event_ts": inspect_event.event_ts or "", "kind": inspect_event.kind,
        "status": result.status,
    }
    if result.error_type in ("authentication", "timeout", "invalid_response", "classification_failure"):
        payload["error_type"] = result.error_type
    if result.status != "error":
        if result.method in ("Decisions", "Luna", "LLM", "LLM-fallback", "Mock"):
            payload["method"] = result.method
        if result.method in ("Luna", "LLM", "LLM-fallback") and isinstance(chat_model, str) and len(chat_model) <= 200:
            payload["chat_model"] = chat_model
        if (result.score_kind in ("violation_score", "warn_probability")
                and type(result.score_value) in (float, int) and math.isfinite(result.score_value)
                and type(result.score_max) in (float, int) and math.isfinite(result.score_max)):
            payload.update(score_value=result.score_value, score_max=result.score_max, score_kind=result.score_kind)
    try:
        client = boto3.client("lambda", config=Config(connect_timeout=0.5, read_timeout=0.5,
                                                      retries={"total_max_attempts": 1}))
        response = client.invoke(FunctionName=function_name, InvocationType="Event",
                                 Payload=json.dumps(payload).encode("utf-8"))
        if response.get("StatusCode") != 202:
            logger.warning("history_submit_failed")
            return False
        return True
    except Exception:
        logger.warning("history_submit_failed")
        return False
