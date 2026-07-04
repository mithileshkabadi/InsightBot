import logging

from langgraph.graph import END, START, StateGraph

from app.graph.nodes import (
    fallback_node,
    rag_node,
    route_from_state,
    router_node,
    sql_node,
)
from app.graph.state import ChatGraphState


logger = logging.getLogger(__name__)


def build_chat_graph():
    workflow = StateGraph(ChatGraphState)
    workflow.add_node("router", router_node)
    workflow.add_node("sql_node", sql_node)
    workflow.add_node("rag_node", rag_node)
    workflow.add_node("fallback_node", fallback_node)

    workflow.add_edge(START, "router")
    workflow.add_conditional_edges(
        "router",
        route_from_state,
        {
            "sql": "sql_node",
            "rag": "rag_node",
            "fallback": "fallback_node",
        },
    )
    workflow.add_edge("sql_node", END)
    workflow.add_edge("rag_node", END)
    workflow.add_edge("fallback_node", END)
    return workflow.compile()


CHAT_GRAPH = build_chat_graph()


def run_chat_graph(question: str) -> dict:
    initial_state: ChatGraphState = {
        "question": question,
        "route": "fallback",
        "sql_result": {},
        "rag_result": {},
        "final_answer": "",
        "error": None,
    }
    try:
        final_state = CHAT_GRAPH.invoke(initial_state)
    except Exception as exc:
        logger.exception("LangGraph chat workflow failed")
        return {
            "question": question,
            "route": "fallback",
            "final_answer": (
                "I can help with attendance analytics, SQL-based attendance questions, "
                "or project documentation questions."
            ),
            "error": f"Graph workflow failed: {exc}",
            "response": {
                "answer": (
                    "I can help with attendance analytics, SQL-based attendance questions, "
                    "or project documentation questions."
                ),
                "route": "fallback",
                "error": f"Graph workflow failed: {exc}",
            },
        }
    return dict(final_state)
