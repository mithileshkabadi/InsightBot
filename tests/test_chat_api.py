from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1]))

from fastapi.testclient import TestClient

import app.main as main_module
from app.main import app


client = TestClient(app)


def test_health_returns_status_ok():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert "llm_enabled" in response.json()


def test_chat_works_for_total_attendance(monkeypatch):
    monkeypatch.setattr(
        main_module,
        "run_chat_graph",
        lambda message: {
            "response": {
                "domain": "attendance",
                "intent": "total_attendance",
                "answer": "The total attendance is 169,000.",
                "data": {"total_attendance": 169000},
                "route": "sql",
                "llm_used": False,
            }
        },
    )

    response = client.post("/chat", json={"message": "What is the total attendance?"})

    assert response.status_code == 200
    assert response.json()["intent"] == "total_attendance"
    assert response.json()["route"] == "sql"
    assert response.json()["llm_used"] is False


def test_chat_works_for_date_range(monkeypatch):
    monkeypatch.setattr(
        main_module,
        "run_chat_graph",
        lambda message: {
            "response": {
                "domain": "attendance",
                "intent": "date_range",
                "answer": "Attendance data is loaded from 2026-01-01 to 2026-12-31.",
                "data": {"start_date": "2026-01-01", "end_date": "2026-12-31"},
                "route": "sql",
                "llm_used": False,
            }
        },
    )

    response = client.post("/chat", json={"message": "What date range is loaded?"})

    assert response.status_code == 200
    assert response.json()["intent"] == "date_range"


def test_chat_works_for_unknown(monkeypatch):
    monkeypatch.setattr(
        main_module,
        "run_chat_graph",
        lambda message: {
            "response": {
                "domain": "attendance",
                "intent": "fallback",
                "answer": "I can answer attendance questions.",
                "data": {},
                "route": "fallback",
                "llm_used": False,
            }
        },
    )

    response = client.post("/chat", json={"message": "Can you predict next year?"})

    assert response.status_code == 200
    assert response.json()["intent"] == "fallback"


def test_chat_accepts_question_field(monkeypatch):
    monkeypatch.setattr(
        main_module,
        "run_chat_graph",
        lambda message: {
            "response": {
                "answer": f"received: {message}",
                "route": "rag",
                "data": {},
                "llm_used": False,
            }
        },
    )

    response = client.post("/chat", json={"question": "Explain the ETL files"})

    assert response.status_code == 200
    assert response.json()["answer"] == "received: Explain the ETL files"
    assert response.json()["route"] == "rag"
