from core.config import Settings, get_settings
from core.db import get_connection
from core.domain_loader import load_domain
from core.answer_framer import frame_rag_answer, frame_sql_answer, suggestions_for_intent
from core.intent_service import classify_message
from core.llm_service import generate_answer
from core.response_builder import build_response, deterministic_answer
from rag.rag_service import answer_with_rag


EXACT_SQL_INTENTS = {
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
}


def route_message(message, settings: Settings | None = None):
    active_settings = settings or get_settings()
    domain = load_domain(active_settings.domain)
    intent_result = classify_message(message, active_settings)

    if intent_result.get("skip_query"):
        response = build_response(active_settings.domain, intent_result)
        response["suggestions"] = suggestions_for_intent(intent_result["intent"])
        return response

    if intent_result.get("rag"):
        rag_result = answer_with_rag(
            message,
            active_settings,
            intent=intent_result["intent"],
        )
        answer = frame_rag_answer(
            message,
            rag_result.get("data", {}).get("context", []),
            rag_result["answer"],
        )
        return {
            "domain": active_settings.domain,
            "intent": intent_result["intent"],
            "answer": answer,
            "data": rag_result.get("data", {}),
            "rag_used": rag_result.get("rag_used", False),
            "llm_used": rag_result.get("llm_used", False),
            "suggestions": suggestions_for_intent(intent_result["intent"]),
            **({"llm_model": rag_result["llm_model"]} if "llm_model" in rag_result else {}),
            **({"rag_error": rag_result["rag_error"]} if "rag_error" in rag_result else {}),
        }

    query_function = getattr(domain.queries, f"get_{intent_result['intent']}")
    with get_connection(active_settings) as connection:
        query_result = query_function(connection, **intent_result["params"])

    fallback_answer = deterministic_answer(query_result)
    framed_answer = frame_sql_answer(
        message,
        intent_result["intent"],
        query_result["data"],
        fallback_answer,
    )
    if intent_result["intent"] in EXACT_SQL_INTENTS:
        llm_result = {
            "answer": framed_answer,
            "llm_used": False,
            "llm_model": active_settings.ollama_model,
        }
    else:
        llm_result = generate_answer(
            message,
            intent_result["intent"],
            query_result["data"],
            fallback_answer,
            active_settings,
        )
        llm_result["answer"] = framed_answer
    return build_response(active_settings.domain, intent_result, query_result, llm_result)


def supported_intents(settings: Settings | None = None):
    active_settings = settings or get_settings()
    domain = load_domain(active_settings.domain)
    return {
        "domain": active_settings.domain,
        "intents": domain.intents.supported_intents(),
    }
