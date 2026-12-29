"""Asynchronous Notion history worker; raises fixed errors for managed retry."""
import math
import os

import boto3
from .services.config import _optional_history_db_id
from .services.message_history import HistoryWriter
from .services.models import InspectEvent, ModerationResult


def _get_notion_key() -> str:
    response = boto3.client("ssm").get_parameter(
        Name=os.environ["NOTION_API_KEY_PARAM_NAME"], WithDecryption=True,
    )
    return response["Parameter"]["Value"]


def lambda_handler(payload: dict, context) -> dict:
    try:
        required = ("event_id", "team_id", "channel_id", "message_ts")
        if not isinstance(payload, dict) or not all(isinstance(payload.get(k), str) and 0 < len(payload[k]) <= 200 for k in required):
            raise ValueError("invalid identity")
        if payload.get("status") not in ("violation", "non_violation", "error") or payload.get("kind") not in ("new_message", "edited_message"):
            raise ValueError("invalid outcome")
        event_ts = payload.get("event_ts", "")
        if not isinstance(event_ts, str) or len(event_ts) > 200:
            raise ValueError("invalid timestamp")
        status = payload["status"]
        error_type = payload.get("error_type")
        if status == "error" and error_type not in ("authentication", "timeout", "invalid_response", "classification_failure"):
            raise ValueError("invalid error")
        score_kind, score, maximum = payload.get("score_kind"), payload.get("score_value"), payload.get("score_max")
        if score_kind is not None and (score_kind not in ("violation_score", "warn_probability") or type(score) not in (int, float) or type(maximum) not in (int, float) or not math.isfinite(score) or not math.isfinite(maximum)):
            raise ValueError("invalid score")
        event = InspectEvent(payload["kind"], payload["team_id"], payload["channel_id"], "", payload["message_ts"], "", event_ts=event_ts)
        result = ModerationResult({"violation": True, "non_violation": False, "error": None}[status], "low", [], "", "", error_type=error_type if status == "error" else None, method=payload.get("method"), score_value=score, score_kind=score_kind, score_max=maximum)
        db_id = _optional_history_db_id()
        api_key = _get_notion_key()
        if not db_id or not api_key:
            raise ValueError("history configuration unavailable")
        HistoryWriter(api_key, db_id).record(event, payload["event_id"], result, payload.get("chat_model", ""))
        return {"ok": True}
    except Exception:
        # Do not expose request contents, API responses, secrets or exception text.
        raise RuntimeError("history_worker_failed") from None
