import re

from core.config import Settings, get_settings
from llm.ollama_client import OllamaClient, OllamaError
from llm.prompts import build_answer_prompt


def should_use_llm(settings: Settings | None = None):
    active_settings = settings or get_settings()
    return active_settings.use_llm


def ollama_status(settings: Settings | None = None):
    active_settings = settings or get_settings()
    if not active_settings.use_llm:
        return {
            "llm_enabled": False,
            "ollama_available": None,
            "ollama_model": active_settings.ollama_model,
        }

    client = OllamaClient(active_settings.ollama_host, active_settings.ollama_model)
    return {
        "llm_enabled": True,
        "ollama_available": client.health_check(),
        "ollama_model": active_settings.ollama_model,
    }


def _normalize_text(value):
    return str(value).lower().replace(",", "")


def _required_fact_tokens(value):
    tokens = []
    if isinstance(value, dict):
        for nested_value in value.values():
            tokens.extend(_required_fact_tokens(nested_value))
        return tokens
    if isinstance(value, list):
        for item in value:
            tokens.extend(_required_fact_tokens(item))
        return tokens
    if value is None:
        return tokens

    text = str(value)
    if text:
        tokens.append(text)
    if isinstance(value, int):
        tokens.append(f"{value:,}")
    return tokens


def _token_is_present(answer, token):
    normalized_token = _normalize_text(token)
    if not normalized_token:
        return True
    if normalized_token.isdigit():
        pattern = rf"(?<!\d){re.escape(normalized_token)}(?!\d)"
        return re.search(pattern, _normalize_text(answer)) is not None
    return normalized_token in _normalize_text(answer)


def _preserves_sql_facts(answer, sql_result):
    required_tokens = _required_fact_tokens(sql_result)
    for token in required_tokens:
        if not _token_is_present(answer, token):
            return False
    return True


def _passes_answer_quality(answer, fallback_answer):
    normalized_answer = answer.lower()
    normalized_fallback = fallback_answer.lower()
    max_length = max(len(fallback_answer) * 2, 180)
    code_markers = ["```", "print(", "elif ", "if ", "{", "}", "[", "]"]

    if len(answer) > max_length:
        return False
    if any(marker in normalized_answer for marker in code_markers):
        return False
    if "unavailable" in normalized_answer and "unavailable" not in normalized_fallback:
        return False
    return True


def generate_answer(
    user_question,
    intent,
    sql_result,
    fallback_answer,
    settings: Settings | None = None,
):
    active_settings = settings or get_settings()
    if not active_settings.use_llm:
        return {
            "answer": fallback_answer,
            "llm_used": False,
            "llm_model": active_settings.ollama_model,
        }

    prompt = build_answer_prompt(
        active_settings.domain,
        user_question,
        intent,
        sql_result,
    )
    client = OllamaClient(active_settings.ollama_host, active_settings.ollama_model)
    try:
        answer = client.generate(prompt)
    except OllamaError as exc:
        return {
            "answer": fallback_answer,
            "llm_used": False,
            "llm_model": active_settings.ollama_model,
            "llm_error": f"{exc} Returned fallback answer.",
        }

    if not answer:
        return {
            "answer": fallback_answer,
            "llm_used": False,
            "llm_model": active_settings.ollama_model,
            "llm_error": "Ollama returned an empty answer. Returned fallback answer.",
        }

    if not _preserves_sql_facts(answer, sql_result):
        return {
            "answer": fallback_answer,
            "llm_used": False,
            "llm_model": active_settings.ollama_model,
            "llm_error": "Ollama answer did not preserve SQL facts. Returned fallback answer.",
        }

    if not _passes_answer_quality(answer, fallback_answer):
        return {
            "answer": fallback_answer,
            "llm_used": False,
            "llm_model": active_settings.ollama_model,
            "llm_error": "Ollama answer did not pass quality checks. Returned fallback answer.",
        }

    return {
        "answer": answer,
        "llm_used": True,
        "llm_model": active_settings.ollama_model,
    }
