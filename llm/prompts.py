import json


def build_answer_prompt(domain: str, user_question: str, intent: str, sql_result: dict | list) -> str:
    if domain == "attendance":
        return build_attendance_answer_prompt(user_question, intent, sql_result)
    safe_result = json.dumps(sql_result, default=str, sort_keys=True)
    return (
        f"You are a {domain} analytics assistant.\n"
        "Use only the provided SQL result.\n"
        "Do not invent numbers.\n"
        "Keep the answer concise.\n\n"
        f"User question: {user_question}\n"
        f"Intent: {intent}\n"
        f"SQL result: {safe_result}\n\n"
        "Answer:"
    )


def build_attendance_answer_prompt(user_question: str, intent: str, sql_result: dict | list) -> str:
    safe_result = json.dumps(sql_result, default=str, sort_keys=True)
    return (
        "You are an attendance analytics assistant.\n"
        "Use only the provided SQL result.\n"
        "Do not invent numbers.\n"
        "Do not mention data that is not provided.\n"
        "If result is empty, say the data is unavailable.\n"
        "Keep the answer concise.\n"
        "Do not expose raw records.\n"
        "Do not mention internal SQL unless useful.\n\n"
        f"User question: {user_question}\n"
        f"Intent: {intent}\n"
        f"SQL result: {safe_result}\n\n"
        "Answer:"
    )


def build_rag_prompt(user_question, retrieved_context):
    safe_context = json.dumps(retrieved_context, default=str, sort_keys=True)
    return (
        "You are an attendance analytics assistant.\n"
        "Use only the retrieved context.\n"
        "Do not invent numbers.\n"
        "Do not calculate new totals from partial retrieved context.\n"
        "When giving an overview, mention only facts present in the context.\n"
        "If context is insufficient, say the data is unavailable.\n"
        "Keep the response concise, usually 2 to 4 sentences.\n"
        "Do not mention raw rows.\n"
        "Do not write code, JSON, or pseudo-code.\n"
        "Do not expose internal implementation details.\n\n"
        f"User question: {user_question}\n"
        f"Retrieved context: {safe_context}\n\n"
        "Answer:"
    )
