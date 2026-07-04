from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1]))

from core.answer_framer import frame_fallback_answer
from core.intent_service import classify_message
from domains.attendance.intents import classify_intent


def test_natural_total_attendance_phrase():
    assert classify_intent("How many students showed up overall?")["intent"] == "total_attendance"


def test_natural_top_grade_phrase():
    assert classify_intent("Which class had the best turnout?")["intent"] == "top_grade"


def test_natural_timing_phrase():
    assert classify_intent("What time slot is busiest?")["intent"] == "attendance_by_timing"


def test_natural_program_phrase():
    assert classify_intent("How are programs performing?")["intent"] == "attendance_by_program"


def test_natural_story_phrase_routes_to_rag():
    result = classify_intent("Tell me the main attendance story")

    assert result["intent"] == "trend_summary"
    assert result["rag"] is True


def test_staff_focus_phrase_routes_to_rag():
    result = classify_intent("What should staff focus on?")

    assert result["intent"] == "trend_summary"
    assert result["rag"] is True


def test_prediction_fallback_message_is_specific():
    answer = frame_fallback_answer("Can you predict next year attendance?")

    assert "forecasting is not available yet" in answer


def test_intent_service_uses_high_confidence_rules():
    result = classify_message("Which class had the best turnout?")

    assert result["intent"] == "top_grade"
    assert result["classification_source"] == "rules"
