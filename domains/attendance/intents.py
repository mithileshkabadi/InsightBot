import re


UNKNOWN_ANSWER = (
    "I can answer attendance questions about totals, records, date range, "
    "grades, programs, timings, specific dates, and broader attendance summaries."
)

DATE_PATTERN = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
TIME_PATTERN = re.compile(
    r"\b(?P<hour>\d{1,2}):(?P<minute>\d{2})(?::(?P<second>\d{2}))?(?P<period>\s*(?:am|pm))?\b",
    re.IGNORECASE,
)
GRADE_PATTERNS = [
    ("Kindergarten", re.compile(r"\bkindergarten\b|\bkindergarden\b", re.IGNORECASE)),
    ("1st Grade", re.compile(r"\b1st\s*grade\b|\bfirst\s*grade\b", re.IGNORECASE)),
    ("2nd Grade", re.compile(r"\b2nd\s*grade\b|\bsecond\s*grade\b", re.IGNORECASE)),
    ("3rd Grade", re.compile(r"\b3rd\s*grade\b|\bthird\s*grade\b", re.IGNORECASE)),
    ("4th Grade", re.compile(r"\b4th\s*grade\b|\bfourth\s*grade\b", re.IGNORECASE)),
    ("5th Grade", re.compile(r"\b5th\s*grade\b|\bfifth\s*grade\b", re.IGNORECASE)),
]


def supported_intents():
    return [
        "total_attendance",
        "record_count",
        "date_range",
        "attendance_by_grade",
        "top_grade",
        "attendance_by_program",
        "top_program",
        "bottom_program",
        "attendance_by_timing",
        "attendance_by_date",
        "attendance_by_date_range",
        "attendance_by_date_grade",
        "attendance_by_date_grade_timing",
        "top_attendance_day_for_grade",
        "rag_summary",
        "trend_summary",
        "monthly_comparison",
        "anomaly_summary",
        "unknown",
    ]


RAG_INTENTS = {
    "rag_summary",
    "trend_summary",
    "monthly_comparison",
    "anomaly_summary",
}


def classify_intent(message: str):
    text = message.lower().strip()
    date_matches = DATE_PATTERN.findall(text)
    date_match = DATE_PATTERN.search(text)
    grade = extract_grade(message)
    timing = extract_timing(message)

    if _is_prediction_question(text) or _is_unrelated_question(text):
        return _result("unknown", answer=UNKNOWN_ANSWER, skip_query=True, confidence=0.95)

    if "anomal" in text or "outlier" in text:
        return _result("anomaly_summary", rag=True, confidence=0.95)
    if ("compare" in text or "stronger" in text or "weaker" in text) and "month" in text:
        return _result("monthly_comparison", rag=True, confidence=0.92)
    if _has_any(
        text,
        [
            "trend",
            "trends",
            "pattern",
            "patterns",
            "changed over time",
            "main attendance story",
            "attendance story",
            "what is going on",
            "going on with attendance",
            "staff pay attention",
            "staff focus",
            "insights",
            "not just numbers",
        ],
    ):
        return _result("trend_summary", rag=True, confidence=0.9)
    if (
        "overview" in text
        or "summarize" in text
        or "summary" in text
        or "architecture" in text
        or "document" in text
        or "documentation" in text
        or "etl" in text
        or "explain" in text
        or "file" in text
        or "files" in text
        or "policy" in text
        or "report" in text
    ):
        return _result("rag_summary", rag=True, confidence=0.9)

    if len(date_matches) >= 2 and _is_date_range_question(text):
        start_date, end_date = _ordered_date_range(date_matches[0], date_matches[1])
        return _result(
            "attendance_by_date_range",
            params={"start_date": start_date, "end_date": end_date},
            confidence=0.99,
        )
    if date_match and grade and timing:
        return _result(
            "attendance_by_date_grade_timing",
            params={"date": date_match.group(0), "grade": grade, "timing": timing},
            confidence=0.99,
        )
    if date_match and grade:
        return _result(
            "attendance_by_date_grade",
            params={"date": date_match.group(0), "grade": grade},
            confidence=0.98,
        )
    if grade and _has_any(text, ["which day", "what day", "which date", "what date"]) and _has_any(
        text,
        ["highest", "most", "strongest", "best"],
    ):
        return _result(
            "top_attendance_day_for_grade",
            params={"grade": grade},
            confidence=0.97,
        )
    if date_match or ("attendance on" in text):
        if not date_match:
            return _result(
                "attendance_by_date",
                params={"date": None},
                answer="Please provide a date in YYYY-MM-DD format.",
                skip_query=True,
                confidence=0.95,
            )
        return _result(
            "attendance_by_date",
            params={"date": date_match.group(0)},
            confidence=0.98,
        )
    if "date range" in text or "start and end" in text or "dates are available" in text:
        return _result("date_range", confidence=0.95)
    if _has_any(text, ["record", "records", "row", "rows"]):
        return _result("record_count", confidence=0.86)
    if _has_any(
        text,
        [
            "timing",
            "time slot",
            "busiest",
            "session",
            "sessions",
            "attend the most",
            "when do students",
        ],
    ):
        return _result("attendance_by_timing", confidence=0.9)
    if _has_any(text, ["class had the best", "grade performed best", "attendance strongest"]):
        return _result("top_grade", confidence=0.92)
    if "grade" in text and _has_any(text, ["highest", "top", "best", "strongest", "most"]):
        return _result("top_grade", confidence=0.95)
    if "program" in text and _has_any(text, ["highest", "top", "best", "strongest", "most"]):
        return _result("top_program", confidence=0.95)
    if "program" in text and _has_any(
        text,
        ["underperforming", "lowest", "least", "weakest", "worst", "low performing"],
    ):
        return _result("bottom_program", confidence=0.95)
    if "grade" in text or "class" in text:
        return _result("attendance_by_grade", confidence=0.82)
    if _has_any(
        text,
        [
            "program",
            "programs",
            "participation",
            "program-wise",
            "program performing",
            "programs performing",
        ],
    ):
        return _result("attendance_by_program", confidence=0.9)
    if _has_any(
        text,
        [
            "total",
            "overall",
            "showed up overall",
            "overall turnout",
            "total participation",
            "participation count",
            "how many students attended",
            "how many students showed up",
        ],
    ):
        return _result("total_attendance", confidence=0.92)

    return _result("unknown", answer=UNKNOWN_ANSWER, skip_query=True, confidence=0.25)


def resolve_intent(question):
    return classify_intent(question)["intent"]


def is_rag_intent(intent):
    return intent in RAG_INTENTS


def extract_grade(message):
    for grade, pattern in GRADE_PATTERNS:
        if pattern.search(message):
            return grade
    return None


def extract_timing(message):
    match = TIME_PATTERN.search(message)
    if not match:
        return None

    hour = int(match.group("hour"))
    minute = int(match.group("minute"))
    second = int(match.group("second") or 0)
    period = (match.group("period") or "").strip().lower()

    if period == "pm" and hour != 12:
        hour += 12
    elif period == "am" and hour == 12:
        hour = 0

    if hour > 23 or minute > 59 or second > 59:
        return None
    return f"{hour:02d}:{minute:02d}:{second:02d}"


def _result(
    intent,
    params=None,
    answer=None,
    skip_query=False,
    rag=False,
    confidence=1.0,
):
    result = {
        "intent": intent,
        "params": params or {},
        "confidence": confidence,
    }
    if answer:
        result["answer"] = answer
    if skip_query:
        result["skip_query"] = True
    if rag:
        result["rag"] = True
    return result


def _has_any(text, phrases):
    return any(phrase in text for phrase in phrases)


def _is_prediction_question(text):
    return _has_any(
        text,
        ["predict", "forecast", "next year", "future attendance", "will attendance"],
    )


def _is_date_range_question(text):
    return _has_any(
        text,
        [
            "between",
            "from",
            "to",
            "through",
            "range",
            "start",
            "end",
        ],
    ) or _has_any(text, ["total", "count", "attendance"])


def _ordered_date_range(first_date, second_date):
    if first_date <= second_date:
        return first_date, second_date
    return second_date, first_date


def _is_unrelated_question(text):
    unrelated_terms = ["weather", "stock", "recipe", "joke", "personal", "favorite"]
    return _has_any(text, unrelated_terms) and "attendance" not in text
