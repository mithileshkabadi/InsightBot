import logging

from app.graph.state import ChatGraphState
from core import chat_router
from core.answer_framer import frame_fallback_answer, frame_rag_answer, suggestions_for_intent
from core.config import get_settings
from core.intent_service import classify_message
from rag.rag_service import answer_with_rag


logger = logging.getLogger(__name__)

def router_node(state: ChatGraphState) -> ChatGraphState:
    question = state.get("question", "")
    route = classify_route(question)
    logger.info("LangGraph route selected: %s", route)
    return {**state, "route": route}


def classify_route(question: str):
    text = question.lower().strip()
    if not text:
        return "fallback"

    settings = get_settings()
    try:
        intent_result = classify_message(question, settings)
    except Exception as exc:
        logger.warning("Intent classification failed in graph router: %s", exc)
        intent_result = {"intent": "unknown"}

    if intent_result.get("rag"):
        return "rag"
    if intent_result.get("intent") != "unknown":
        return "sql"
    return "fallback"


def route_from_state(state: ChatGraphState):
    return state.get("route", "fallback")


def sql_node(state: ChatGraphState) -> ChatGraphState:
    question = state["question"]
    try:
        sql_result = chat_router.route_message(question)
        return {
            **state,
            "sql_result": sql_result,
            "final_answer": sql_result.get("answer", ""),
            "response": {**sql_result, "route": "sql"},
        }
    except Exception as exc:
        logger.exception("SQL graph node failed")
        return _fallback_state(state, f"SQL route failed: {exc}")


def rag_node(state: ChatGraphState) -> ChatGraphState:
    question = state["question"]
    try:
        settings = get_settings()
        intent = _rag_intent(question, settings)
        rag_result = answer_with_rag(question, settings, intent=intent)
        answer = frame_rag_answer(
            question,
            rag_result.get("data", {}).get("context", []),
            rag_result["answer"],
        )
        response = {
            "domain": settings.domain,
            "intent": intent or "rag_summary",
            "answer": answer,
            "data": rag_result.get("data", {}),
            "route": "rag",
            "rag_used": rag_result.get("rag_used", False),
            "llm_used": rag_result.get("llm_used", False),
            "suggestions": suggestions_for_intent(intent or "rag_summary"),
        }
        if "llm_model" in rag_result:
            response["llm_model"] = rag_result["llm_model"]
        if "rag_error" in rag_result:
            response["rag_error"] = rag_result["rag_error"]
        return {
            **state,
            "rag_result": rag_result,
            "final_answer": answer,
            "response": response,
        }
    except Exception as exc:
        logger.exception("RAG graph node failed")
        return _fallback_state(state, f"RAG route failed: {exc}")


def fallback_node(state: ChatGraphState) -> ChatGraphState:
    return _fallback_state(state)


def _rag_intent(question, settings):
    try:
        intent_result = classify_message(question, settings)
    except Exception:
        return "rag_summary"
    if intent_result.get("rag"):
        return intent_result["intent"]
    return "rag_summary"


def _fallback_state(state, error=None):
    fallback_answer = frame_fallback_answer(state.get("question", ""))
    response = {
        "domain": get_settings().domain,
        "intent": "fallback",
        "answer": fallback_answer,
        "data": {},
        "route": "fallback",
        "llm_used": False,
        "suggestions": suggestions_for_intent("unknown"),
    }
    if error:
        response["error"] = error
    return {
        **state,
        "route": "fallback",
        "final_answer": fallback_answer,
        "response": response,
        "error": error,
    }
