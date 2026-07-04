from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1]))

from fastapi.testclient import TestClient

from app.main import app
from core.chat_router import route_message
from core.config import Settings
from llm.prompts import build_rag_prompt
from rag.chunker import chunk_documents
from rag.rag_service import answer_with_rag, rebuild_rag_index
from rag.summary_generator import generate_monthly_summaries
from rag.vector_store import VectorStoreError


client = TestClient(app)


def settings(use_rag=True):
    return Settings(
        domain="attendance",
        data_source="excel",
        excel_file_path=Path("data/StudentData.xlsx"),
        google_sheet_id="",
        google_sheet_gid="0",
        google_service_account_json="",
        postgres_host="localhost",
        postgres_port="5432",
        postgres_db="ecommerce",
        postgres_user="admin",
        postgres_password="admin",
        use_llm=True,
        ollama_host="http://localhost:11434",
        ollama_model="llama3.2:1b",
        use_rag=use_rag,
        chroma_host="localhost",
        chroma_port="8000",
        chroma_collection="attendance_summaries",
        ollama_embed_model="nomic-embed-text",
    )


def test_monthly_summary_generation_returns_aggregated_documents(monkeypatch):
    executed = {}

    def fake_fetch_all(connection, sql, params=None):
        executed["sql"] = sql
        return [
            {
                "month": "2026-05",
                "total_attendance": 12345,
                "average_attendance_per_grade_day": 42.5,
                "record_count": 290,
            }
        ]

    monkeypatch.setattr(
        "rag.summary_generator._fetch_all",
        fake_fetch_all,
    )

    documents = generate_monthly_summaries(object())

    assert documents[0]["id"] == "attendance_monthly_2026_05"
    assert documents[0]["metadata"]["summary_type"] == "monthly"
    assert "12,345" in documents[0]["text"]
    assert "daily maximum counts per grade" in documents[0]["text"]
    assert "43." in documents[0]["text"]
    assert "42.5" not in documents[0]["text"]
    assert "ROUND(AVG(max_count))::int" in executed["sql"]
    assert "student_id" not in documents[0]["text"]
    assert "email" not in documents[0]["text"]
    assert "phone" not in documents[0]["text"]


def test_chunker_returns_chunks():
    chunks = chunk_documents(
        [
            {
                "id": "attendance_monthly_2026_05",
                "text": "In May 2026, total attendance was 12,345.",
                "metadata": {"domain": "attendance"},
            }
        ]
    )

    assert chunks == [
        {
            "id": "attendance_monthly_2026_05",
            "text": "In May 2026, total attendance was 12,345.",
            "metadata": {"domain": "attendance"},
        }
    ]


def test_rag_prompt_includes_context():
    prompt = build_rag_prompt(
        "Summarize attendance trends",
        [{"text": "Monthly attendance increased in May.", "metadata": {"domain": "attendance"}}],
    )

    assert "Monthly attendance increased in May." in prompt
    assert "Use only the retrieved context" in prompt


def test_chat_router_uses_rag_for_summary_questions(monkeypatch):
    monkeypatch.setattr(
        "core.chat_router.answer_with_rag",
        lambda message, active_settings, intent=None: {
            "answer": "Attendance increased during spring months.",
            "data": {"context": [], "context_count": 0},
            "rag_used": True,
            "llm_used": True,
            "llm_model": "llama3.2:1b",
        },
    )

    response = route_message("Summarize attendance trends", settings())

    assert response["intent"] == "trend_summary"
    assert response["rag_used"] is True
    assert response["answer"] == "Attendance increased during spring months."


def test_rag_fallback_when_chroma_unavailable(monkeypatch):
    def unavailable(question, top_k=5, settings=None):
        raise VectorStoreError("Chroma unavailable")

    monkeypatch.setattr("rag.rag_service.retrieve_relevant_context", unavailable)

    response = answer_with_rag("Summarize attendance trends", settings())

    assert response["rag_used"] is False
    assert response["llm_used"] is False
    assert "Chroma unavailable" in response["rag_error"]


def test_rag_rebuild_resets_collection_before_upsert(monkeypatch):
    calls = []

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

    monkeypatch.setattr("rag.rag_service.get_connection", lambda settings: FakeConnection())
    monkeypatch.setattr(
        "rag.rag_service.generate_all_summaries",
        lambda connection: [
            {
                "id": "attendance_monthly_2026_03",
                "text": "In 2026-03, total attendance was 13,491.",
                "metadata": {"domain": "attendance"},
            }
        ],
    )
    monkeypatch.setattr("rag.rag_service.reset_collection", lambda settings: calls.append("reset"))

    def fake_upsert(chunks, settings):
        calls.append("upsert")
        return len(chunks)

    monkeypatch.setattr("rag.rag_service.upsert_documents", fake_upsert)

    response = rebuild_rag_index(settings())

    assert response["indexed_documents"] == 1
    assert calls == ["reset", "upsert"]


def test_rag_answer_with_unbacked_percentage_returns_retrieved_summary(monkeypatch):
    monkeypatch.setattr(
        "rag.rag_service.retrieve_relevant_context",
        lambda question, top_k=5, settings=None: [
            {
                "id": "attendance_monthly_2026_05",
                "text": "In 2026-05, total attendance was 12,345.",
                "metadata": {"domain": "attendance"},
            }
        ],
    )
    monkeypatch.setattr(
        "rag.rag_service.OllamaClient.generate",
        lambda self, prompt: "Attendance increased by 12%.",
    )

    response = answer_with_rag("Summarize attendance trends", settings())

    assert response["rag_used"] is True
    assert response["llm_used"] is False
    assert "12,345" in response["answer"]


def test_rag_answer_with_unbacked_multi_year_claim_returns_retrieved_summary(monkeypatch):
    monkeypatch.setattr(
        "rag.rag_service.retrieve_relevant_context",
        lambda question, top_k=5, settings=None: [
            {
                "id": "attendance_monthly_2027_03",
                "text": (
                    "In 2027-03, total attendance was 5,198 using daily maximum counts "
                    "per grade. The average attendance per grade-day was 38."
                ),
                "metadata": {"domain": "attendance"},
            }
        ],
    )
    monkeypatch.setattr(
        "rag.rag_service.OllamaClient.generate",
        lambda self, prompt: "March 2027 saw the highest attendance in three years.",
    )

    response = answer_with_rag("Summarize attendance trends", settings())

    assert response["rag_used"] is True
    assert response["llm_used"] is False
    assert "Relevant attendance summaries" in response["answer"]
    assert "three years" not in response["answer"]
    assert "safety checks" in response["rag_error"]


def test_rag_rebuild_endpoint(monkeypatch):
    monkeypatch.setattr(
        "app.main.rebuild_rag_index",
        lambda: {
            "status": "ok",
            "domain": "attendance",
            "indexed_documents": 25,
            "collection": "attendance_summaries",
        },
    )

    response = client.post("/rag/rebuild")

    assert response.status_code == 200
    assert response.json()["indexed_documents"] == 25


def test_rag_status_endpoint(monkeypatch):
    monkeypatch.setattr(
        "app.main.rag_status",
        lambda settings=None: {
            "rag_enabled": True,
            "chroma_available": True,
            "collection": "attendance_summaries",
            "document_count": 25,
        },
    )

    response = client.get("/rag/status")

    assert response.status_code == 200
    assert response.json()["chroma_available"] is True
