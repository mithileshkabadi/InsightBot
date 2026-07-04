from decimal import Decimal, ROUND_HALF_UP

from psycopg2.extras import RealDictCursor


TABLE_NAME = "attendance.student_attendance"


def _fetch_all(connection, sql, params=None):
    with connection.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute(sql, params or ())
        return [dict(row) for row in cursor.fetchall()]


def _document(doc_id, text, summary_type, **metadata):
    return {
        "id": doc_id,
        "text": text,
        "metadata": {
            "domain": "attendance",
            "summary_type": summary_type,
            **metadata,
        },
    }


def generate_daily_summaries(connection):
    rows = _fetch_all(
        connection,
        f"""
        SELECT date, SUM(max_count) AS total_attendance
        FROM (
            SELECT date, grade, MAX(student_count) AS max_count
            FROM {TABLE_NAME}
            GROUP BY date, grade
        ) daily_grade_max
        GROUP BY date
        ORDER BY date;
        """,
    )
    return [
        _document(
            f"attendance_daily_{row['date']}",
            f"On {row['date']}, total attendance was {int(row['total_attendance']):,}.",
            "daily",
            period=str(row["date"]),
        )
        for row in rows
    ]


def generate_monthly_summaries(connection):
    rows = _fetch_all(
        connection,
        f"""
        SELECT
            TO_CHAR(date, 'YYYY-MM') AS month,
            SUM(max_count) AS total_attendance,
            ROUND(AVG(max_count))::int AS average_attendance_per_grade_day,
            COUNT(*) AS record_count
        FROM (
            SELECT date, grade, MAX(student_count) AS max_count
            FROM {TABLE_NAME}
            GROUP BY date, grade
        ) daily_grade_max
        GROUP BY month
        ORDER BY month;
        """,
    )
    return [
        _document(
            f"attendance_monthly_{row['month'].replace('-', '_')}",
            (
                f"In {row['month']}, total attendance was {int(row['total_attendance']):,} "
                "using daily maximum counts per grade. "
                f"The average attendance per grade-day was "
                f"{_round_whole(row['average_attendance_per_grade_day']):,}."
            ),
            "monthly",
            period=row["month"],
        )
        for row in rows
    ]


def generate_grade_summary(connection):
    rows = _fetch_all(
        connection,
        f"""
        SELECT grade, SUM(max_count) AS total_attendance
        FROM (
            SELECT date, grade, MAX(student_count) AS max_count
            FROM {TABLE_NAME}
            GROUP BY date, grade
        ) daily_grade_max
        GROUP BY grade
        ORDER BY total_attendance DESC;
        """,
    )
    summary = "; ".join(
        f"{row['grade']}: {int(row['total_attendance']):,}" for row in rows
    )
    return [
        _document(
            "attendance_grade_summary",
            f"Attendance by grade totals are: {summary}.",
            "grade",
        )
    ]


def generate_program_summary(connection):
    rows = _fetch_all(
        connection,
        f"""
        SELECT program, SUM(max_count) AS total_attendance
        FROM (
            SELECT date, grade, program, MAX(student_count) AS max_count
            FROM {TABLE_NAME}
            GROUP BY date, grade, program
        ) daily_grade_program_max
        GROUP BY program
        ORDER BY total_attendance DESC;
        """,
    )
    summary = "; ".join(
        f"{row['program']}: {int(row['total_attendance']):,}" for row in rows
    )
    return [
        _document(
            "attendance_program_summary",
            f"Attendance by program totals are: {summary}.",
            "program",
        )
    ]


def generate_timing_summary(connection):
    rows = _fetch_all(
        connection,
        f"""
        SELECT timing, SUM(student_count) AS total_attendance
        FROM {TABLE_NAME}
        GROUP BY timing
        ORDER BY total_attendance DESC;
        """,
    )
    summary = "; ".join(
        f"{row['timing']}: {int(row['total_attendance']):,}" for row in rows
    )
    return [
        _document(
            "attendance_timing_summary",
            f"Attendance by timing snapshot totals are: {summary}.",
            "timing",
        )
    ]


def generate_data_quality_summary(connection):
    rows = _fetch_all(
        connection,
        f"""
        SELECT
            COUNT(*) AS record_count,
            COUNT(*) FILTER (WHERE student_count IS NULL) AS missing_student_count,
            COUNT(*) FILTER (WHERE student_count < 0) AS negative_student_count,
            MIN(date) AS start_date,
            MAX(date) AS end_date
        FROM {TABLE_NAME};
        """,
    )
    row = rows[0]
    return [
        _document(
            "attendance_data_quality_summary",
            (
                f"The attendance dataset has {int(row['record_count']):,} records "
                f"from {row['start_date']} to {row['end_date']}. "
                f"Missing student_count values: {int(row['missing_student_count']):,}. "
                f"Negative student_count values: {int(row['negative_student_count']):,}."
            ),
            "data_quality",
        )
    ]


def generate_all_summaries(connection):
    documents = []
    documents.extend(generate_daily_summaries(connection))
    documents.extend(generate_monthly_summaries(connection))
    documents.extend(generate_grade_summary(connection))
    documents.extend(generate_program_summary(connection))
    documents.extend(generate_timing_summary(connection))
    documents.extend(generate_data_quality_summary(connection))
    return documents


def _round_whole(value):
    return int(Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
