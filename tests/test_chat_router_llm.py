from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1]))

from core.chat_router import route_message
from core.config import Settings


def settings(use_llm):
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
        use_llm=use_llm,
        ollama_host="http://localhost:11434",
        ollama_model="llama3.2:1b",
        use_rag=False,
        chroma_host="localhost",
        chroma_port="8000",
        chroma_collection="attendance_summaries",
        ollama_embed_model="nomic-embed-text",
    )


class FakeConnection:
    def __enter__(self):
        return object()

    def __exit__(self, exc_type, exc_value, traceback):
        return False


def test_exact_total_attendance_skips_llm(monkeypatch):
    def fake_query(connection):
        return {
            "data": {"total_attendance": 169000},
            "answer_template": "The total attendance is {total_attendance}.",
        }

    monkeypatch.setattr("core.chat_router.get_connection", lambda active_settings: FakeConnection())
    monkeypatch.setattr(
        "domains.attendance.queries.get_total_attendance",
        fake_query,
    )

    response = route_message("What is the total attendance?", settings(True))

    assert response["intent"] == "total_attendance"
    assert response["answer"].startswith("The total attendance is 169,000")
    assert "avoid double-counting" in response["answer"]
    assert response["llm_used"] is False
    assert "llm_error" not in response
