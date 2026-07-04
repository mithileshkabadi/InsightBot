from core.answer_framer import frame_fallback_answer, suggestions_for_intent


def format_value(value):
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, list):
        return "; ".join(str(item) for item in value)
    return str(value)


def build_response(domain, intent_result, query_result=None, llm_result=None):
    if intent_result.get("skip_query"):
        return {
            "domain": domain,
            "intent": intent_result["intent"],
            "answer": frame_fallback_answer(intent_result.get("message", intent_result.get("answer", ""))),
            "data": {},
            "llm_used": False,
            "suggestions": suggestions_for_intent(intent_result["intent"]),
        }

    query_result = query_result or {"data": {}, "answer_template": ""}
    data = query_result["data"]
    formatted_data = {key: format_value(value) for key, value in data.items()}
    fallback_answer = query_result["answer_template"].format(**formatted_data)
    llm_result = llm_result or {"answer": fallback_answer, "llm_used": False}
    response = {
        "domain": domain,
        "intent": intent_result["intent"],
        "answer": llm_result["answer"],
        "data": data,
        "llm_used": llm_result["llm_used"],
    }
    if "llm_model" in llm_result:
        response["llm_model"] = llm_result["llm_model"]
    if "llm_error" in llm_result:
        response["llm_error"] = llm_result["llm_error"]
    response["suggestions"] = suggestions_for_intent(intent_result["intent"])
    return response


def deterministic_answer(query_result):
    data = query_result["data"]
    formatted_data = {key: format_value(value) for key, value in data.items()}
    return query_result["answer_template"].format(**formatted_data)
