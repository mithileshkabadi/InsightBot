from typing import Any, Literal, TypedDict


Route = Literal["sql", "rag", "fallback"]


class ChatGraphState(TypedDict, total=False):
    question: str
    route: Route
    sql_result: dict[str, Any]
    rag_result: dict[str, Any]
    final_answer: str
    response: dict[str, Any]
    error: str | None
