from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1]))

from orchestration.flows import attendance_refresh_flow
from orchestration import tasks


def test_orchestration_task_imports():
    assert tasks.run_etl_task is not None
    assert tasks.validate_postgres_task is not None
    assert tasks.rebuild_rag_index_task is not None
    assert tasks.check_api_health_task is not None
    assert tasks.check_rag_status_task is not None


def test_etl_task_calls_existing_pipeline(monkeypatch):
    monkeypatch.setattr(
        "orchestration.tasks.run_pipeline",
        lambda settings: {
            "domain": "attendance",
            "table": "attendance.student_attendance",
            "row_count": 6264,
        },
    )

    result = tasks.run_etl_task.fn()

    assert result["etl_completed"] is True
    assert result["row_count"] == 6264


def test_rag_rebuild_task_calls_existing_service(monkeypatch):
    monkeypatch.setenv("ORCHESTRATION_REBUILD_RAG", "true")
    monkeypatch.setattr(
        "orchestration.tasks.rebuild_rag_index",
        lambda settings: {
            "status": "ok",
            "domain": "attendance",
            "indexed_documents": 277,
            "collection": "attendance_summaries",
        },
    )

    result = tasks.rebuild_rag_index_task.fn()

    assert result["rag_rebuilt"] is True
    assert result["indexed_documents"] == 277


def test_rag_rebuild_task_can_skip(monkeypatch):
    monkeypatch.setenv("ORCHESTRATION_REBUILD_RAG", "false")

    result = tasks.rebuild_rag_index_task.fn()

    assert result["rag_rebuilt"] is False
    assert result["collection"] == "attendance_summaries"


def test_validate_postgres_task_returns_expected_fields(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.index = 0

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def execute(self, sql):
            return None

        def fetchone(self):
            self.index += 1
            if self.index == 1:
                return {"table_name": "attendance.student_attendance"}
            if self.index == 2:
                return {
                    "row_count": 6264,
                    "start_date": "2026-01-01",
                    "end_date": "2026-12-31",
                }
            return {
                "row_count": 6264,
                "total_attendance": 69334,
                "start_date": "2026-01-01",
                "end_date": "2026-12-31",
            }

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def cursor(self, cursor_factory=None):
            return FakeCursor()

    monkeypatch.setattr("orchestration.tasks.get_connection", lambda settings: FakeConnection())

    result = tasks.validate_postgres_task.fn()

    assert result["table_exists"] is True
    assert result["row_count"] == 6264
    assert result["total_attendance"] == 69334
    assert result["start_date"] == "2026-01-01"
    assert result["end_date"] == "2026-12-31"


def test_check_rag_status_task_validates_document_count(monkeypatch):
    monkeypatch.setattr(
        "orchestration.tasks.rag_status",
        lambda settings: {
            "rag_enabled": True,
            "chroma_available": True,
            "collection": "attendance_summaries",
            "document_count": 277,
        },
    )

    result = tasks.check_rag_status_task.fn()

    assert result["document_count"] == 277


def test_flow_can_be_constructed():
    assert attendance_refresh_flow.name == "attendance-refresh-flow"
