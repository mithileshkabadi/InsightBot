from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1]))

from app.graph.nodes import classify_route, fallback_node, rag_node, sql_node
from app.graph.workflow import run_chat_graph


def test_graph_router_selects_sql_route():
    assert classify_route("What is the total attendance?") == "sql"


def test_graph_router_selects_rag_route():
    assert classify_route("Explain what the ETL utility files do.") == "rag"


def test_graph_router_selects_fallback_route():
    assert classify_route("Tell me something random.") == "fallback"


def test_graph_router_keeps_unknown_intent_on_fallback():
    assert classify_route("attendance banana spaceship") == "fallback"


def test_sql_node_reuses_chat_router(monkeypatch):
    monkeypatch.setattr(
        "app.graph.nodes.chat_router.route_message",
        lambda question: {
            "answer": "The total attendance is 169,000.",
            "data": {"total_attendance": 169000},
            "llm_used": False,
        },
    )

    state = sql_node({"question": "What is the total attendance?", "route": "sql"})

    assert state["final_answer"] == "The total attendance is 169,000."
    assert state["sql_result"]["data"]["total_attendance"] == 169000
    assert state["response"]["route"] == "sql"


def test_rag_node_reuses_rag_service(monkeypatch):
    monkeypatch.setattr(
        "app.graph.nodes.answer_with_rag",
        lambda question, settings, intent=None: {
            "answer": "The ETL files load attendance data.",
            "data": {"context": [], "context_count": 0},
            "rag_used": True,
            "llm_used": False,
        },
    )

    state = rag_node({"question": "Explain the ETL utility files.", "route": "rag"})

    assert state["final_answer"] == "The ETL files load attendance data."
    assert state["rag_result"]["rag_used"] is True
    assert state["response"]["route"] == "rag"


def test_fallback_node_returns_helpful_answer():
    state = fallback_node({"question": "Tell me something random.", "route": "fallback"})

    assert state["response"]["route"] == "fallback"
    assert "attendance analytics" in state["final_answer"]


def test_run_chat_graph_returns_final_state(monkeypatch):
    monkeypatch.setattr(
        "app.graph.nodes.chat_router.route_message",
        lambda question: {
            "answer": "There are 6,264 attendance records loaded.",
            "data": {"record_count": 6264},
            "llm_used": False,
        },
    )

    state = run_chat_graph("How many records are loaded?")

    assert state["route"] == "sql"
    assert state["response"]["answer"] == "There are 6,264 attendance records loaded."
