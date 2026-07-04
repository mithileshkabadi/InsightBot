from pathlib import Path
import sys

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))

from domains.attendance.transform import normalize_source_dataframe, transform
from core.config import Settings
from core.pipeline import _attendance_diagnostics


def source_frame():
    return pd.DataFrame(
        [
            ["", "", "", "", "Grades", "", "", "", "", ""],
            [
                "Date",
                "Days",
                "Timing",
                "Program",
                "Kindergarden",
                "1st Grade",
                "2nd Grade",
                "3rd Grade",
                "4th Grade",
                "5th Grade",
            ],
            ["5/1/2026", "Friday", "4:00 PM", "General", "10", "11", "12", "13", "14", "15"],
        ]
    )


def test_normalize_and_transform_source_data():
    normalized = normalize_source_dataframe(source_frame())
    transformed = transform(source_frame())

    assert "Kindergarten" in normalized.columns
    assert len(transformed) == 6
    assert min(row["date"] for row in transformed).isoformat() == "2026-05-01"
    assert sum(row["student_count"] for row in transformed) == 75
    assert "Kindergarten" in [row["grade"] for row in transformed]


def test_transform_rejects_missing_columns():
    with pytest.raises(ValueError, match="Missing required"):
        transform(
            pd.DataFrame(
                [
                    ["Date", "Days", "Timing", "Program"],
                    ["5/1/2026", "Friday", "4:00 PM", "General"],
                ]
            )
        )


def test_attendance_diagnostics_use_daily_grade_max():
    rows = [
        {"date": "2026-01-01", "grade": "2nd Grade", "student_count": 10},
        {"date": "2026-01-01", "grade": "2nd Grade", "student_count": 15},
        {"date": "2026-01-01", "grade": "4th Grade", "student_count": 20},
        {"date": "2026-01-02", "grade": "2nd Grade", "student_count": 12},
    ]
    settings = Settings(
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
        use_llm=False,
        ollama_host="http://localhost:11434",
        ollama_model="llama3.2:1b",
        use_rag=False,
        chroma_host="localhost",
        chroma_port="8000",
        chroma_collection="attendance_summaries",
        ollama_embed_model="nomic-embed-text",
    )

    diagnostics = _attendance_diagnostics(settings, source_frame(), rows)

    assert diagnostics["corrected_total_attendance"] == 47
    assert diagnostics["top_grade"] == "2nd Grade"
    assert diagnostics["top_grade_total"] == 27
