from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1]))

from core.answer_framer import frame_sql_answer
from core.chat_router import route_message
from core.config import Settings


class FakeConnection:
    def __enter__(self):
        return object()

    def __exit__(self, exc_type, exc_value, traceback):
        return False


def settings():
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
        use_rag=False,
        chroma_host="localhost",
        chroma_port="8000",
        chroma_collection="attendance_summaries",
        ollama_embed_model="nomic-embed-text",
    )


def test_exact_date_grade_timing_chat_answer(monkeypatch):
    def fake_query(connection, date, grade, timing):
        return {
            "data": {
                "date": date,
                "grade": grade,
                "timing": timing,
                "attendance_count": 45,
            },
            "answer_template": "Attendance for {grade} on {date} at {timing} was {attendance_count}.",
        }

    monkeypatch.setattr("core.chat_router.get_connection", lambda active_settings: FakeConnection())
    monkeypatch.setattr(
        "domains.attendance.queries.get_attendance_by_date_grade_timing",
        fake_query,
    )

    response = route_message(
        "What was attendance for 4th Grade on 2026-01-06 at 16:30:00?",
        settings(),
    )

    assert response["intent"] == "attendance_by_date_grade_timing"
    assert response["answer"] == "The attendance for 4th Grade on 2026-01-06 at 16:30:00 was 45."
    assert response["llm_used"] is False


def test_date_grade_chat_answer_uses_max_language(monkeypatch):
    def fake_query(connection, date, grade):
        return {
            "data": {
                "date": date,
                "grade": grade,
                "attendance_count": 52,
            },
            "answer_template": "Attendance for {grade} on {date} was {attendance_count}.",
        }

    monkeypatch.setattr("core.chat_router.get_connection", lambda active_settings: FakeConnection())
    monkeypatch.setattr("domains.attendance.queries.get_attendance_by_date_grade", fake_query)

    response = route_message("What was attendance for 4th Grade on 2026-01-06?", settings())

    assert response["intent"] == "attendance_by_date_grade"
    assert "52" in response["answer"]
    assert "maximum count across available time slots" in response["answer"]
    assert response["llm_used"] is False


def test_date_total_answer_explains_grade_max_sum():
    answer = frame_sql_answer(
        "What was total attendance on 2026-01-06?",
        "attendance_by_date",
        {"date": date(2026, 1, 6), "total_attendance": 250},
        "Attendance on 2026-01-06 was 250.",
    )

    assert "maximum count per grade" in answer
    assert "250" in answer


def test_date_range_chat_answer_uses_range_not_first_date(monkeypatch):
    def fake_query(connection, start_date, end_date):
        return {
            "data": {
                "start_date": start_date,
                "end_date": end_date,
                "total_attendance": 25000,
            },
            "answer_template": (
                "Attendance from {start_date} to {end_date} was {total_attendance}."
            ),
        }

    monkeypatch.setattr("core.chat_router.get_connection", lambda active_settings: FakeConnection())
    monkeypatch.setattr("domains.attendance.queries.get_attendance_by_date_range", fake_query)

    response = route_message(
        "Give me total attendance count from date 2026-01-19 to 2026-05-27",
        settings(),
    )

    assert response["intent"] == "attendance_by_date_range"
    assert "2026-01-19" in response["answer"]
    assert "2026-05-27" in response["answer"]
    assert "25,000" in response["answer"]
    assert response["llm_used"] is False


def test_overall_total_answer_explains_double_counting():
    answer = frame_sql_answer(
        "What is the total attendance?",
        "total_attendance",
        {"total_attendance": 1000},
        "The total attendance is 1,000.",
    )

    assert "daily maximum attendance per grade" in answer
    assert "avoid double-counting" in answer


def test_top_attendance_day_for_grade_chat_answer(monkeypatch):
    def fake_query(connection, grade):
        return {
            "data": {
                "date": "2026-01-06",
                "grade": grade,
                "attendance_count": 56,
            },
            "answer_template": (
                "The highest attendance day for {grade} was {date} with {attendance_count}."
            ),
        }

    monkeypatch.setattr("core.chat_router.get_connection", lambda active_settings: FakeConnection())
    monkeypatch.setattr("domains.attendance.queries.get_top_attendance_day_for_grade", fake_query)

    response = route_message("which day has the highest attendance for 4th Grade", settings())

    assert response["intent"] == "top_attendance_day_for_grade"
    assert "4th Grade" in response["answer"]
    assert "2026-01-06" in response["answer"]
    assert "56" in response["answer"]
    assert response["llm_used"] is False


def test_underperforming_program_uses_sql_not_rag(monkeypatch):
    def fake_query(connection):
        return {
            "data": {
                "program": "Modified",
                "total_attendance": 1200,
            },
            "answer_template": (
                "The lower-performing program is {program} with {total_attendance} attendance."
            ),
        }

    monkeypatch.setattr("core.chat_router.get_connection", lambda active_settings: FakeConnection())
    monkeypatch.setattr("domains.attendance.queries.get_bottom_program", fake_query)

    response = route_message("which program seems underperforming?", settings())

    assert response["intent"] == "bottom_program"
    assert "Modified" in response["answer"]
    assert "1,200" in response["answer"]
    assert response["llm_used"] is False
