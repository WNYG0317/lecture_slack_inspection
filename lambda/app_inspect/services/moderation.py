from typing import Optional
from openai import OpenAI
from .models import ModerationResult, normalize_result
from .violation_detector import ViolationDetector, classification_error_type



def _confidence_to_severity(confidence: float) -> str:
    """確信度をseverityレベルに変換"""
    if confidence >= 0.8:
        return "high"
    if confidence >= 0.5:
        return "medium"
    return "low"


def run_moderation(
    client: OpenAI,
    model: str,
    message_text: str,
    extra_articles: Optional[list] = None,
) -> ModerationResult:
    """違反検出: 全条文 (articles.json + extra_articles) を LLM に渡して判定。

    extra_articles は WS ローカルルール条文 (Notion 条文マスタ DB の workspace 列で
    紐付いた条文) を想定。
    """
    try:
        detector = ViolationDetector(
            openai_client=client,
            judge_model=model,
        )
        result = detector.detect(message_text, extra_articles=extra_articles)

        return normalize_result({
            "is_violation": result.is_violation,
            "error_type": result.error_type,
            "severity": _confidence_to_severity(result.confidence),
            "categories": [result.category] if result.category else [],
            "rationale": result.reason,
            "recommended_reply": "",
            "confidence": result.confidence,
            "article_id": result.article_id,
            "method": result.method,
            "score_value": getattr(result, "score_value", None),
            "score_kind": getattr(result, "score_kind", None),
            "score_max": getattr(result, "score_max", None),
        })
    except Exception as e:
        return normalize_result({
            "is_violation": None,
            "error_type": classification_error_type(e),
            "method": None,
        })
