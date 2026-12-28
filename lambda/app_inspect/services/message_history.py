"""Best-effort, opt-in Notion history. This module never logs API responses."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Callable

import requests

from .models import InspectEvent, ModerationResult
from .violation_detector import DECISIONS_MODEL

logger = logging.getLogger(__name__)
API = "https://api.notion.com/v1"


def _rich(value: str) -> dict:
    return {"rich_text": [{"text": {"content": value}}]}


class HistoryWriter:
    def __init__(self, api_key: str, database_id: str):
        self.database_id = database_id
        self.headers = {"Authorization": f"Bearer {api_key}", "Notion-Version": "2022-06-28"}

    def begin(self, event: InspectEvent, event_id: str | None) -> str | None:
        # Never guess a stable delivery key; leave moderation unaffected.
        if not all(isinstance(v, str) and v for v in
                   (event_id, event.team_id, event.channel_id, event.message_ts)):
            logger.warning("history_missing_identity")
            return None
        query = requests.post(
            f"{API}/databases/{self.database_id}/query", headers=self.headers,
            json={"filter": {"property": "Event ID", "rich_text": {"equals": event_id}}, "page_size": 2},
            timeout=3,
        )
        query.raise_for_status()
        data = query.json()
        if not isinstance(data, dict) or not isinstance(data.get("results"), list):
            raise ValueError("invalid query response")
        if data["results"] or data.get("has_more"):
            logger.warning("history_existing_event")
            return None
        now = datetime.now(timezone.utc).isoformat()
        properties = {
            "Name": {"title": [{"text": {"content": "Slack event"}}]},
            "Event ID": _rich(event_id), "Team ID": _rich(event.team_id),
            "Channel ID": _rich(event.channel_id), "Message TS": _rich(event.message_ts),
            "Event TS": _rich(event.event_ts or ""), "Event kind": _rich(event.kind),
            "Status": {"select": {"name": "pending"}},
            "Recorded at": {"date": {"start": now}}, "Preserve": {"checkbox": False},
        }
        response = requests.post(
            f"{API}/pages", headers=self.headers,
            json={"parent": {"database_id": self.database_id}, "properties": properties}, timeout=3,
        )
        response.raise_for_status()
        page_id = response.json().get("id")
        if not isinstance(page_id, str) or not page_id:
            raise ValueError("missing page id")
        return page_id

    def finish(self, page_id: str, result: ModerationResult, chat_model: str) -> None:
        props = self._result_properties(result, chat_model)
        response = requests.patch(f"{API}/pages/{page_id}", headers=self.headers,
                                  json={"properties": props}, timeout=3)
        response.raise_for_status()

    def _result_properties(self, result: ModerationResult, chat_model: str) -> dict:
        props = {"Status": {"select": {"name": result.status}}}
        if result.error_type in {"authentication", "timeout", "invalid_response", "classification_failure"}:
            props["Error type"] = _rich(result.error_type)
        # Method is available, but the numeric confidence may be synthetic or defaulted.
        if result.status in ("violation", "non_violation"):
            if result.method in ("Decisions", "Luna", "LLM", "LLM-fallback", "Mock"):
                props["Method"] = _rich(result.method)
            if result.method == "Decisions":
                props["Model"] = _rich(DECISIONS_MODEL)
            elif result.method in ("Luna", "LLM", "LLM-fallback") and isinstance(chat_model, str) and chat_model:
                props["Model"] = _rich(chat_model)
            if (result.score_kind in ("violation_score", "warn_probability")
                    and type(result.score_value) in (int, float)
                    and type(result.score_max) in (int, float)):
                props["Score"] = {"number": result.score_value}
                props["Score kind"] = _rich(result.score_kind)
                props["Score maximum"] = {"number": result.score_max}
        return props

    def record(self, event: InspectEvent, event_id: str, result: ModerationResult, chat_model: str) -> None:
        """Create the terminal outcome directly; a retry may still race or duplicate."""
        query = requests.post(
            f"{API}/databases/{self.database_id}/query", headers=self.headers,
            json={"filter": {"property": "Event ID", "rich_text": {"equals": event_id}}, "page_size": 2}, timeout=3,
        )
        query.raise_for_status()
        data = query.json()
        if not isinstance(data, dict) or not isinstance(data.get("results"), list):
            raise ValueError("invalid query response")
        if data["results"] or data.get("has_more"):
            logger.warning("history_duplicate_detected" if len(data["results"]) > 1 or data.get("has_more") else "history_existing_event")
            return
        props = {
            "Name": {"title": [{"text": {"content": "Slack event"}}]},
            "Event ID": _rich(event_id), "Team ID": _rich(event.team_id),
            "Channel ID": _rich(event.channel_id), "Message TS": _rich(event.message_ts),
            "Event TS": _rich(event.event_ts or ""), "Event kind": _rich(event.kind),
            "Recorded at": {"date": {"start": datetime.now(timezone.utc).isoformat()}},
            "Preserve": {"checkbox": False},
            **self._result_properties(result, chat_model),
        }
        response = requests.post(f"{API}/pages", headers=self.headers,
                                 json={"parent": {"database_id": self.database_id}, "properties": props}, timeout=3)
        response.raise_for_status()


def wrap_moderation(writer: HistoryWriter, event: InspectEvent, event_id: str | None,
                    moderate: Callable[[str], ModerationResult], chat_model: str):
    def run(text: str) -> ModerationResult:
        page_id = None
        try:
            page_id = writer.begin(event, event_id)
        except Exception:
            logger.warning("history_begin_failed")
        result = moderate(text)
        if page_id:
            try:
                writer.finish(page_id, result, chat_model)
            except Exception:
                logger.warning("history_finish_failed")
        return result
    return run


def retention_dry_run(pages: list[dict], now: datetime) -> dict[str, list[str]]:
    """Classify supplied snapshots only; never fetch, update, archive, or delete pages."""
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    result: dict[str, list[str]] = {"eligible": [], "preserved": [], "review": []}
    for page in pages:
        page_id = page.get("id")
        if not isinstance(page_id, str) or not page_id:
            raise ValueError("page missing id")
        try:
            props = page["properties"]
            flag = props["Preserve"]["checkbox"]
            if not isinstance(flag, bool):
                raise ValueError("invalid preservation flag")
            if flag:
                result["preserved"].append(page_id)
                continue
            recorded = datetime.fromisoformat(props["Recorded at"]["date"]["start"].replace("Z", "+00:00"))
            if recorded.tzinfo is None or recorded.utcoffset() is None:
                raise ValueError("missing timezone")
            if now >= recorded + timedelta(days=90):
                result["eligible"].append(page_id)
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
            result["review"].append(page_id)
    return result
