def frame_sql_answer(user_question, intent, sql_result, fallback_answer):
    data = sql_result or {}
    if intent == "total_attendance":
        total = _fmt(data.get("total_attendance"))
        return (
            f"The total attendance is {total}, calculated by summing the daily maximum "
            "attendance per grade to avoid double-counting students across time slots."
        )
    if intent == "record_count":
        count = _fmt(data.get("record_count"))
        return f"There are {count} attendance records loaded. This is the row count currently available for analysis."
    if intent == "date_range":
        return (
            f"Attendance data is loaded from {data.get('start_date')} to {data.get('end_date')}. "
            "Use this range when asking date-specific questions."
        )
    if intent == "top_grade":
        return (
            f"{data.get('grade')} has the highest attendance, with "
            f"{_fmt(data.get('total_attendance'))} total attendance. This shows where participation "
            "was strongest in the loaded dataset."
        )
    if intent == "top_program":
        return (
            f"{data.get('program')} has the highest attendance, with "
            f"{_fmt(data.get('total_attendance'))} total attendance. This identifies the strongest "
            "program participation in the loaded dataset."
        )
    if intent == "bottom_program":
        return (
            f"{data.get('program')} has the lowest attendance, with "
            f"{_fmt(data.get('total_attendance'))} total attendance. This may be the program "
            "to review first when looking for lower participation."
        )
    if intent == "attendance_by_program":
        return (
            f"Attendance by program is: {data.get('summary')}. This helps compare participation "
            "across program types."
        )
    if intent == "attendance_by_grade":
        return (
            f"Attendance by grade is: {data.get('summary')}. This helps identify where student "
            "participation is strongest or weakest."
        )
    if intent == "attendance_by_timing":
        return (
            f"Attendance by timing snapshot totals are: {data.get('summary')}. These are "
            "time-slot snapshot totals, not unique attendance counts."
        )
    if intent == "attendance_by_date":
        return (
            f"Total attendance on {data.get('date')} was {_fmt(data.get('total_attendance'))}, "
            "calculated by taking the maximum count per grade for that day and summing those "
            "grade-level counts."
        )
    if intent == "attendance_by_date_range":
        return (
            f"Total attendance from {data.get('start_date')} to {data.get('end_date')} was "
            f"{_fmt(data.get('total_attendance'))}, calculated by taking the maximum count "
            "per grade for each day in that range and summing those daily grade-level counts."
        )
    if intent == "attendance_by_date_grade":
        return (
            f"The attendance for {data.get('grade')} on {data.get('date')} was "
            f"{_fmt(data.get('attendance_count'))}, based on the maximum count across "
            "available time slots for that day."
        )
    if intent == "attendance_by_date_grade_timing":
        return (
            f"The attendance for {data.get('grade')} on {data.get('date')} at "
            f"{data.get('timing')} was {_fmt(data.get('attendance_count'))}."
        )
    if intent == "top_attendance_day_for_grade":
        return (
            f"The highest attendance day for {data.get('grade')} was {data.get('date')}, "
            f"with {_fmt(data.get('attendance_count'))} students. This uses the maximum "
            "count across available time slots for that grade on each day."
        )
    return fallback_answer


def frame_rag_answer(user_question, retrieved_context, rag_answer):
    if not rag_answer:
        return frame_fallback_answer(user_question)
    if retrieved_context and _sounds_unhelpfully_empty(rag_answer):
        selected = [item.get("text", "").rstrip(".") for item in retrieved_context[:3]]
        selected = [item for item in selected if item]
        if selected:
            return "Relevant attendance summaries: " + "; ".join(selected) + "."
    return rag_answer


def frame_fallback_answer(user_question):
    text = user_question.lower()
    if any(word in text for word in ["predict", "forecast", "next year", "future"]):
        return (
            "I can summarize historical attendance, but forecasting is not available yet. "
            "I can help you review trends, compare programs, or identify high and low attendance periods."
        )
    return (
        "I’m focused on attendance analytics. You can ask about totals, grades, programs, "
        "timings, specific dates, or attendance trends."
    )


def suggestions_for_intent(intent):
    suggestions = {
        "total_attendance": [
            "Show attendance by program",
            "Which grade has the highest attendance?",
            "Summarize attendance trends",
        ],
        "top_grade": [
            "Show attendance by grade",
            "What is attendance by program?",
            "Compare attendance by timing",
        ],
        "attendance_by_program": [
            "Which program has the highest attendance?",
            "Which program seems underperforming?",
            "Compare attendance by timing",
        ],
        "bottom_program": [
            "What is attendance by program?",
            "Which program has the highest attendance?",
            "Summarize attendance trends",
        ],
        "attendance_by_timing": [
            "What is attendance by program?",
            "Which grade has the highest attendance?",
            "Give me an attendance overview",
        ],
        "attendance_by_date": [
            "What is attendance by program?",
            "Which grade has the highest attendance?",
            "Show attendance by timing",
        ],
        "attendance_by_date_range": [
            "Which grade has the highest attendance?",
            "Show attendance by program",
            "Summarize attendance trends",
        ],
        "attendance_by_date_grade": [
            "What was total attendance on 2026-01-06?",
            "Compare attendance by timing",
            "Show attendance by program",
        ],
        "attendance_by_date_grade_timing": [
            "What was attendance for 4th Grade on 2026-01-06?",
            "What was total attendance on 2026-01-06?",
            "Compare attendance by timing",
        ],
        "top_attendance_day_for_grade": [
            "What was attendance for 4th Grade on 2026-01-06?",
            "What was total attendance on 2026-01-06?",
            "Summarize attendance trends",
        ],
        "trend_summary": [
            "What should staff focus on?",
            "Compare attendance by program",
            "Which grade has the highest attendance?",
        ],
        "rag_summary": [
            "Summarize attendance trends",
            "What is attendance by program?",
            "What time slot is busiest?",
        ],
    }
    return suggestions.get(intent, ["What is the total attendance?", "Give me an attendance overview"])


def _fmt(value):
    if isinstance(value, int):
        return f"{value:,}"
    return str(value)


def _sounds_unhelpfully_empty(answer):
    text = answer.lower()
    return any(
        phrase in text
        for phrase in [
            "data does not provide",
            "data is unavailable",
            "insufficient context",
            "does not include",
        ]
    )
