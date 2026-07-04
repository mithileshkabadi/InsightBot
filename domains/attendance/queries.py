from psycopg2.extras import RealDictCursor


TABLE_NAME = "attendance.student_attendance"
COLUMNS = ["date", "day", "timing", "program", "grade", "student_count"]


def metadata():
    return {"table_name": TABLE_NAME, "columns": COLUMNS}


def _fetch_one(connection, sql, params=None):
    with connection.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute(sql, params or ())
        return dict(cursor.fetchone() or {})


def _fetch_all(connection, sql, params=None):
    with connection.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute(sql, params or ())
        return [dict(row) for row in cursor.fetchall()]


def get_total_attendance(connection):
    row = _fetch_one(
        connection,
        f"""
        SELECT COALESCE(SUM(max_count), 0) AS total_attendance
        FROM (
            SELECT date, grade, MAX(student_count) AS max_count
            FROM {TABLE_NAME}
            GROUP BY date, grade
        ) daily_grade_max;
        """,
    )
    return {
        "data": {"total_attendance": int(row["total_attendance"])},
        "answer_template": "The total attendance is {total_attendance}.",
    }


def get_record_count(connection):
    row = _fetch_one(connection, f"SELECT COUNT(*) AS record_count FROM {TABLE_NAME};")
    return {
        "data": {"record_count": int(row["record_count"])},
        "answer_template": "There are {record_count} attendance records loaded.",
    }


def get_date_range(connection):
    row = _fetch_one(
        connection,
        f"SELECT MIN(date) AS start_date, MAX(date) AS end_date FROM {TABLE_NAME};",
    )
    return {
        "data": {"start_date": row["start_date"], "end_date": row["end_date"]},
        "answer_template": "Attendance data is loaded from {start_date} to {end_date}.",
    }


def get_attendance_by_grade(connection):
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
    return {
        "data": {"grades": rows, "summary": _summarize(rows, "grade")},
        "answer_template": "Attendance by grade: {summary}.",
    }


def get_top_grade(connection):
    row = _fetch_one(
        connection,
        f"""
        SELECT grade, SUM(max_count) AS total_attendance
        FROM (
            SELECT date, grade, MAX(student_count) AS max_count
            FROM {TABLE_NAME}
            GROUP BY date, grade
        ) daily_grade_max
        GROUP BY grade
        ORDER BY total_attendance DESC
        LIMIT 1;
        """,
    )
    return {
        "data": {"grade": row.get("grade"), "total_attendance": int(row["total_attendance"])},
        "answer_template": "The top grade is {grade} with {total_attendance} attendance.",
    }


def get_attendance_by_program(connection):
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
    return {
        "data": {"programs": rows, "summary": _summarize(rows, "program")},
        "answer_template": "Attendance by program: {summary}.",
    }


def get_top_program(connection):
    row = _fetch_one(
        connection,
        f"""
        SELECT program, SUM(max_count) AS total_attendance
        FROM (
            SELECT date, grade, program, MAX(student_count) AS max_count
            FROM {TABLE_NAME}
            GROUP BY date, grade, program
        ) daily_grade_program_max
        GROUP BY program
        ORDER BY total_attendance DESC
        LIMIT 1;
        """,
    )
    return {
        "data": {"program": row.get("program"), "total_attendance": int(row["total_attendance"])},
        "answer_template": "The top program is {program} with {total_attendance} attendance.",
    }


def get_bottom_program(connection):
    row = _fetch_one(
        connection,
        f"""
        SELECT program, SUM(max_count) AS total_attendance
        FROM (
            SELECT date, grade, program, MAX(student_count) AS max_count
            FROM {TABLE_NAME}
            GROUP BY date, grade, program
        ) daily_grade_program_max
        GROUP BY program
        HAVING SUM(max_count) > 0
           AND LOWER(program) <> 'no afterschool'
        ORDER BY total_attendance ASC
        LIMIT 1;
        """,
    )
    return {
        "data": {"program": row.get("program"), "total_attendance": int(row["total_attendance"])},
        "answer_template": (
            "The lower-performing program is {program} with {total_attendance} attendance."
        ),
    }


def get_attendance_by_timing(connection):
    rows = _fetch_all(
        connection,
        f"""
        SELECT timing, SUM(student_count) AS total_attendance
        FROM {TABLE_NAME}
        GROUP BY timing
        ORDER BY total_attendance DESC;
        """,
    )
    return {
        "data": {"timings": rows, "summary": _summarize(rows, "timing")},
        "answer_template": "Attendance by timing snapshot totals: {summary}.",
    }


def get_attendance_by_date(connection, date):
    row = _fetch_one(
        connection,
        f"""
        SELECT %s::date AS date, COALESCE(SUM(max_count), 0) AS total_attendance
        FROM (
            SELECT grade, MAX(student_count) AS max_count
            FROM {TABLE_NAME}
            WHERE date = %s
            GROUP BY grade
        ) daily_grade_max;
        """,
        (date, date),
    )
    return {
        "data": {"date": row.get("date") or date, "total_attendance": int(row["total_attendance"])},
        "answer_template": "Attendance on {date} was {total_attendance}.",
    }


def get_attendance_by_date_range(connection, start_date, end_date):
    row = _fetch_one(
        connection,
        f"""
        SELECT
            %s::date AS start_date,
            %s::date AS end_date,
            COALESCE(SUM(max_count), 0) AS total_attendance
        FROM (
            SELECT date, grade, MAX(student_count) AS max_count
            FROM {TABLE_NAME}
            WHERE date BETWEEN %s AND %s
            GROUP BY date, grade
        ) daily_grade_max;
        """,
        (start_date, end_date, start_date, end_date),
    )
    return {
        "data": {
            "start_date": row.get("start_date") or start_date,
            "end_date": row.get("end_date") or end_date,
            "total_attendance": int(row["total_attendance"]),
        },
        "answer_template": (
            "Attendance from {start_date} to {end_date} was {total_attendance}."
        ),
    }


def get_attendance_by_date_grade(connection, date, grade):
    row = _fetch_one(
        connection,
        f"""
        SELECT date, grade, MAX(student_count) AS attendance_count
        FROM {TABLE_NAME}
        WHERE date = %s
          AND LOWER(grade) = LOWER(%s)
        GROUP BY date, grade;
        """,
        (date, grade),
    )
    return {
        "data": {
            "date": row.get("date") or date,
            "grade": row.get("grade") or grade,
            "attendance_count": int(row.get("attendance_count") or 0),
        },
        "answer_template": "Attendance for {grade} on {date} was {attendance_count}.",
    }


def get_attendance_by_date_grade_timing(connection, date, grade, timing):
    row = _fetch_one(
        connection,
        f"""
        SELECT date, grade, timing, student_count AS attendance_count
        FROM {TABLE_NAME}
        WHERE date = %s
          AND LOWER(grade) = LOWER(%s)
          AND timing = %s;
        """,
        (date, grade, timing),
    )
    return {
        "data": {
            "date": row.get("date") or date,
            "grade": row.get("grade") or grade,
            "timing": row.get("timing") or timing,
            "attendance_count": int(row.get("attendance_count") or 0),
        },
        "answer_template": "Attendance for {grade} on {date} at {timing} was {attendance_count}.",
    }


def get_top_attendance_day_for_grade(connection, grade):
    row = _fetch_one(
        connection,
        f"""
        SELECT date, grade, MAX(student_count) AS attendance_count
        FROM {TABLE_NAME}
        WHERE LOWER(grade) = LOWER(%s)
        GROUP BY date, grade
        ORDER BY attendance_count DESC, date ASC
        LIMIT 1;
        """,
        (grade,),
    )
    return {
        "data": {
            "date": row.get("date"),
            "grade": row.get("grade") or grade,
            "attendance_count": int(row.get("attendance_count") or 0),
        },
        "answer_template": (
            "The highest attendance day for {grade} was {date} with {attendance_count}."
        ),
    }


def _summarize(rows, label_key):
    if not rows:
        return "no loaded rows"
    return "; ".join(
        f"{row[label_key]}: {int(row['total_attendance']):,}" for row in rows
    )
