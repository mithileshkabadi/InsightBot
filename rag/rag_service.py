from core.config import Settings, get_settings
from core.db import get_connection
from llm.ollama_client import OllamaClient, OllamaError
from llm.prompts import build_rag_prompt
from rag.chunker import chunk_documents
from rag.retriever import retrieve_relevant_context
from rag.summary_generator import generate_all_summaries
from rag.vector_store import (
    VectorStoreError,
    collection_count,
    reset_collection,
    upsert_documents,
)


def rebuild_rag_index(settings: Settings | None = None):
    active_settings = settings or get_settings()
    with get_connection(active_settings) as connection:
        documents = generate_all_summaries(connection)
    chunks = chunk_documents(documents)
    reset_collection(active_settings)
    indexed_count = upsert_documents(chunks, active_settings)
    return {
        "status": "ok",
        "domain": active_settings.domain,
        "indexed_documents": indexed_count,
        "collection": active_settings.chroma_collection,
    }


def rag_status(settings: Settings | None = None):
    active_settings = settings or get_settings()
    if not active_settings.use_rag:
        return {
            "rag_enabled": False,
            "chroma_available": None,
            "collection": active_settings.chroma_collection,
            "document_count": None,
        }
    try:
        count = collection_count(active_settings)
    except VectorStoreError:
        return {
            "rag_enabled": True,
            "chroma_available": False,
            "collection": active_settings.chroma_collection,
            "document_count": None,
        }
    return {
        "rag_enabled": True,
        "chroma_available": True,
        "collection": active_settings.chroma_collection,
        "document_count": count,
    }


def answer_with_rag(
    user_question: str,
    settings: Settings | None = None,
    intent: str | None = None,
):
    active_settings = settings or get_settings()
    if not active_settings.use_rag:
        return _fallback("RAG is disabled.", active_settings)

    retrieval_question = _retrieval_question(user_question, intent)
    try:
        context = retrieve_relevant_context(
            retrieval_question,
            top_k=8,
            settings=active_settings,
        )
    except VectorStoreError as exc:
        return _fallback(f"{exc}", active_settings)

    if not context:
        return _fallback("No relevant RAG context was found.", active_settings)

    prompt = build_rag_prompt(user_question, context)
    client = OllamaClient(active_settings.ollama_host, active_settings.ollama_model)
    try:
        answer = client.generate(prompt)
    except OllamaError as exc:
        return _fallback(f"{exc}", active_settings, context)

    if not answer:
        return _fallback("Ollama returned an empty RAG answer.", active_settings, context)

    if not _rag_answer_is_safe(answer, context):
        return {
            "answer": _extractive_answer(context),
            "data": {
                "context": context,
                "context_count": len(context),
            },
            "rag_used": True,
            "llm_used": False,
            "llm_model": active_settings.ollama_model,
            "rag_error": "Ollama RAG answer did not pass safety checks. Returned retrieved summaries.",
        }

    return {
        "answer": answer,
        "data": {
            "context": context,
            "context_count": len(context),
        },
        "rag_used": True,
        "llm_used": True,
        "llm_model": active_settings.ollama_model,
    }


def _fallback(error, settings, context=None):
    return {
        "answer": (
            "I can answer broader attendance summary questions after the RAG index is "
            "available. Try rebuilding the RAG index or ask an exact SQL-backed question."
        ),
        "data": {
            "context": context or [],
            "context_count": len(context or []),
        },
        "rag_used": False,
        "llm_used": False,
        "llm_model": settings.ollama_model,
        "rag_error": f"{error} Returned fallback answer.",
    }


def _retrieval_question(user_question, intent):
    if intent == "rag_summary":
        return (
            "attendance overview grade summary program summary timing summary data quality "
            "monthly attendance totals"
        )
    if intent == "trend_summary":
        return "monthly attendance trend daily attendance totals averages changes over time"
    if intent == "monthly_comparison":
        return "monthly attendance comparison total attendance average attendance by month"
    if intent == "anomaly_summary":
        return "attendance anomalies lowest days highest days data quality missing negative values"
    return user_question


def _rag_answer_is_safe(answer, context):
    context_text = " ".join(item.get("text", "") for item in context)
    unsupported_markers = [
        "absent",
        "individual records",
        "metadata",
        "no one",
        "not provided",
        "not possible",
        "proportion",
        "three years",
        "few years",
        "multi-year",
        "multi year",
    ]
    if "%" in answer and "%" not in context_text:
        return False
    if "provided context" in answer.lower():
        return False
    if "does not offer" in answer.lower():
        return False
    if any(marker in answer.lower() and marker not in context_text.lower() for marker in unsupported_markers):
        return False
    return True


def _extractive_answer(context):
    if not context:
        return "The data is unavailable for this RAG question."
    selected = [item["text"].rstrip(".") for item in context[:3]]
    return "Relevant attendance summaries: " + "; ".join(selected) + "."
