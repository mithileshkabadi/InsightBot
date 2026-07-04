from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1]))

from core.config import Settings
from core.llm_service import generate_answer
from llm.prompts import build_attendance_answer_prompt


def settings(use_llm, ollama_host="http://localhost:11434"):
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
        ollama_host=ollama_host,
        ollama_model="llama3.2:1b",
        use_rag=False,
        chroma_host="localhost",
        chroma_port="8000",
        chroma_collection="attendance_summaries",
        ollama_embed_model="nomic-embed-text",
    )


def test_prompt_builder_uses_only_aggregated_result():
    prompt = build_attendance_answer_prompt(
        "What is the total attendance?",
        "total_attendance",
        {"total_attendance": 169000},
    )

    assert "169000" in prompt
    assert "student_id" not in prompt
    assert "email" not in prompt
    assert "phone" not in prompt


def test_llm_disabled_returns_fallback():
    result = generate_answer(
        "What is the total attendance?",
        "total_attendance",
        {"total_attendance": 169000},
        "The total attendance is 169,000.",
        settings(False),
    )

    assert result["answer"] == "The total attendance is 169,000."
    assert result["llm_used"] is False


def test_ollama_unavailable_returns_fallback():
    result = generate_answer(
        "What is the total attendance?",
        "total_attendance",
        {"total_attendance": 169000},
        "The total attendance is 169,000.",
        settings(True, "http://127.0.0.1:9"),
    )

    assert result["answer"] == "The total attendance is 169,000."
    assert result["llm_used"] is False
    assert "llm_error" in result


def test_llm_answer_that_drops_sql_facts_returns_fallback(monkeypatch):
    monkeypatch.setattr(
        "core.llm_service.OllamaClient.generate",
        lambda self, prompt: "The top grade is 2nd Grade.",
    )

    result = generate_answer(
        "Which grade has the highest attendance?",
        "top_grade",
        {"grade": "2nd Grade", "total_attendance": 28345},
        "The top grade is 2nd Grade with 28,345 attendance.",
        settings(True),
    )

    assert result["answer"] == "The top grade is 2nd Grade with 28,345 attendance."
    assert result["llm_used"] is False
    assert "did not preserve" in result["llm_error"]


def test_llm_answer_that_preserves_sql_facts_is_used(monkeypatch):
    monkeypatch.setattr(
        "core.llm_service.OllamaClient.generate",
        lambda self, prompt: "The top grade is 2nd Grade with 28,345 attendance.",
    )

    result = generate_answer(
        "Which grade has the highest attendance?",
        "top_grade",
        {"grade": "2nd Grade", "total_attendance": 28345},
        "The top grade is 2nd Grade with 28,345 attendance.",
        settings(True),
    )

    assert result["answer"] == "The top grade is 2nd Grade with 28,345 attendance."
    assert result["llm_used"] is True


def test_llm_answer_does_not_match_zero_inside_date(monkeypatch):
    monkeypatch.setattr(
        "core.llm_service.OllamaClient.generate",
        lambda self, prompt: "The attendance on 2026-05-24 is unavailable.",
    )

    result = generate_answer(
        "What was attendance on 2026-05-24?",
        "attendance_by_date",
        {"date": "2026-05-24", "total_attendance": 0},
        "Attendance on 2026-05-24 was 0.",
        settings(True),
    )

    assert result["answer"] == "Attendance on 2026-05-24 was 0."
    assert result["llm_used"] is False
    assert "did not preserve" in result["llm_error"]


def test_llm_answer_with_extra_unavailable_claim_returns_fallback(monkeypatch):
    monkeypatch.setattr(
        "core.llm_service.OllamaClient.generate",
        lambda self, prompt: "The total attendance is 169,000. Data is unavailable without more details.",
    )

    result = generate_answer(
        "What is the total attendance?",
        "total_attendance",
        {"total_attendance": 169000},
        "The total attendance is 169,000.",
        settings(True),
    )

    assert result["answer"] == "The total attendance is 169,000."
    assert result["llm_used"] is False
    assert "quality checks" in result["llm_error"]


def test_llm_answer_with_code_like_text_returns_fallback(monkeypatch):
    monkeypatch.setattr(
        "core.llm_service.OllamaClient.generate",
        lambda self, prompt: "{'program': 'General', 'total_attendance': 149631}",
    )

    result = generate_answer(
        "What is attendance by program?",
        "attendance_by_program",
        {"programs": [{"program": "General", "total_attendance": 149631}]},
        "Attendance by program: General: 149,631.",
        settings(True),
    )

    assert result["answer"] == "Attendance by program: General: 149,631."
    assert result["llm_used"] is False
    assert "quality checks" in result["llm_error"]
