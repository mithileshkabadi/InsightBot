import json
import re

from core.config import Settings, get_settings
from core.domain_loader import load_domain
from llm.ollama_client import OllamaClient, OllamaError


ALLOWED_INTENTS = {
    "total_attendance",
    "record_count",
    "date_range",
    "attendance_by_grade",
    "top_grade",
    "attendance_by_program",
    "top_program",
    "bottom_program",
    "attendance_by_timing",
    "attendance_by_date",
    "attendance_by_date_range",
    "attendance_by_date_grade",
    "attendance_by_date_grade_timing",
    "top_attendance_day_for_grade",
    "trend_summary",
    "rag_summary",
    "monthly_comparison",
    "anomaly_summary",
    "unknown",
}

HIGH_CONFIDENCE_THRESHOLD = 0.72


def classify_with_rules(message, settings: Settings | None = None):
    active_settings = settings or get_settings()
    domain = load_domain(active_settings.domain)
    result = domain.intents.classify_intent(message)
    return _sanitize_result(result)


def classify_with_llm(
    message,
    supported_intents=None,
    settings: Settings | None = None,
):
    active_settings = settings or get_settings()
    if not active_settings.use_llm:
        return _unknown("LLM classification disabled.")

    allowed = [intent for intent in (supported_intents or ALLOWED_INTENTS) if intent in ALLOWED_INTENTS]
    prompt = _build_intent_prompt(message, allowed)
    client = OllamaClient(active_settings.ollama_host, active_settings.ollama_model)
    try:
        raw_response = client.generate(prompt)
    except OllamaError as exc:
        return _unknown(str(exc))

    try:
        payload = json.loads(_extract_json(raw_response))
    except (TypeError, ValueError):
        return _unknown("LLM returned invalid JSON.")

    intent = payload.get("intent")
    if intent not in ALLOWED_INTENTS:
        intent = "unknown"

    params = payload.get("params")
    if not isinstance(params, dict):
        params = {}

    confidence = payload.get("confidence", 0)
    try:
        confidence = float(confidence)
    except (TypeError, ValueError):
        confidence = 0.0

    result = {
        "intent": intent,
        "params": params,
        "confidence": max(0.0, min(confidence, 1.0)),
        "classification_source": "llm",
        "classification_reason": str(payload.get("reason", ""))[:160],
    }
    if intent == "unknown":
        result.update(_unknown().items())
    return _sanitize_result(result)


def classify_message(message, settings: Settings | None = None):
    active_settings = settings or get_settings()
    rule_result = classify_with_rules(message, active_settings)
    rule_result["message"] = message
    if rule_result.get("confidence", 0) >= HIGH_CONFIDENCE_THRESHOLD:
        rule_result["classification_source"] = "rules"
        return rule_result

    llm_result = classify_with_llm(
        message,
        supported_intents=ALLOWED_INTENTS,
        settings=active_settings,
    )
    llm_result["message"] = message
    if llm_result.get("intent") != "unknown" and llm_result.get("confidence", 0) >= 0.55:
        return llm_result

    rule_result["classification_source"] = "rules"
    return rule_result


def _build_intent_prompt(message, allowed_intents):
    allowed = ", ".join(sorted(allowed_intents))
    return (
        "Classify this attendance analytics question into one allowed intent.\n"
        "Return only valid JSON. Do not include markdown.\n"
        "Do not generate SQL.\n"
        f"Allowed intents: {allowed}\n"
        'JSON shape: {"intent":"...","confidence":0.0,"params":{},"reason":"short reason"}\n\n'
        f"Question: {message}\n"
    )


def _extract_json(text):
    text = text.strip()
    if text.startswith("{") and text.endswith("}"):
        return text
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("No JSON object found.")
    return match.group(0)


def _sanitize_result(result):
    intent = result.get("intent", "unknown")
    if intent not in ALLOWED_INTENTS:
        intent = "unknown"
    clean = {**result, "intent": intent, "params": result.get("params") or {}}
    if intent in {"trend_summary", "rag_summary", "monthly_comparison", "anomaly_summary"}:
        clean["rag"] = True
    if intent == "unknown":
        clean.setdefault("skip_query", True)
        clean.setdefault(
            "answer",
            "I’m focused on attendance analytics. You can ask about totals, grades, programs, timings, specific dates, or attendance trends.",
        )
    return clean


def _unknown(reason=""):
    return {
        "intent": "unknown",
        "params": {},
        "confidence": 0.0,
        "skip_query": True,
        "answer": "I’m focused on attendance analytics. You can ask about totals, grades, programs, timings, specific dates, or attendance trends.",
        **({"classification_reason": reason} if reason else {}),
    }
