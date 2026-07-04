from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1]))

from domains.attendance.intents import classify_intent


def test_total_attendance_intent():
    assert classify_intent("What is the total attendance?")["intent"] == "total_attendance"


def test_record_count_intent():
    assert classify_intent("How many records are loaded?")["intent"] == "record_count"


def test_date_range_intent():
    assert classify_intent("What date range is loaded?")["intent"] == "date_range"


def test_top_grade_intent():
    assert classify_intent("Which grade has the highest attendance?")["intent"] == "top_grade"


def test_attendance_by_program_intent():
    assert classify_intent("What is attendance by program?")["intent"] == "attendance_by_program"


def test_underperforming_program_intent():
    result = classify_intent("which program seems underperforming?")

    assert result["intent"] == "bottom_program"
    assert "rag" not in result


def test_attendance_by_date_extracts_date_param():
    result = classify_intent("What was attendance on 2026-05-24?")

    assert result["intent"] == "attendance_by_date"
    assert result["params"]["date"] == "2026-05-24"


def test_attendance_by_date_range_extracts_start_and_end_dates():
    result = classify_intent(
        "Give me total attendance count from date 2026-01-19 to 2026-05-27"
    )

    assert result["intent"] == "attendance_by_date_range"
    assert result["params"]["start_date"] == "2026-01-19"
    assert result["params"]["end_date"] == "2026-05-27"


def test_attendance_by_date_range_orders_reversed_dates():
    result = classify_intent("Attendance between 2026-05-27 and 2026-01-19")

    assert result["intent"] == "attendance_by_date_range"
    assert result["params"]["start_date"] == "2026-01-19"
    assert result["params"]["end_date"] == "2026-05-27"


def test_attendance_by_date_grade_extracts_params():
    result = classify_intent("What was attendance for 4th Grade on 2026-01-06?")

    assert result["intent"] == "attendance_by_date_grade"
    assert result["params"]["date"] == "2026-01-06"
    assert result["params"]["grade"] == "4th Grade"


def test_attendance_by_date_grade_timing_extracts_params():
    result = classify_intent("What was attendance for 4th Grade on 2026-01-06 at 4:30PM?")

    assert result["intent"] == "attendance_by_date_grade_timing"
    assert result["params"]["date"] == "2026-01-06"
    assert result["params"]["grade"] == "4th Grade"
    assert result["params"]["timing"] == "16:30:00"


def test_top_attendance_day_for_grade_intent():
    result = classify_intent("which day has the highest attendance for 4th Grade")

    assert result["intent"] == "top_attendance_day_for_grade"
    assert result["params"]["grade"] == "4th Grade"


def test_unknown_intent():
    assert classify_intent("Can you predict next year?")["intent"] == "unknown"


def test_rag_summary_intent():
    result = classify_intent("Give me an attendance overview")

    assert result["intent"] == "rag_summary"
    assert result["rag"] is True


def test_trend_summary_intent():
    result = classify_intent("What patterns do you notice in attendance?")

    assert result["intent"] == "trend_summary"
    assert result["rag"] is True


def test_monthly_comparison_intent():
    result = classify_intent("Compare attendance by month")

    assert result["intent"] == "monthly_comparison"
    assert result["rag"] is True


def test_anomaly_summary_intent():
    result = classify_intent("Are there any anomalies?")

    assert result["intent"] == "anomaly_summary"
    assert result["rag"] is True
