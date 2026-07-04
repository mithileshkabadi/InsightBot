from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1]))

from domains.attendance import queries


class FakeCursor:
    def __init__(self, one=None, many=None):
        self.one = one
        self.many = many or []
        self.executed = None
        self.params = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, sql, params=()):
        self.executed = sql
        self.params = params

    def fetchone(self):
        return self.one

    def fetchall(self):
        return self.many


class FakeConnection:
    def __init__(self, one=None, many=None):
        self.cursor_instance = FakeCursor(one, many)

    def cursor(self, cursor_factory=None):
        return self.cursor_instance


def test_attendance_metadata_uses_schema_table():
    metadata = queries.metadata()

    assert metadata["table_name"] == "attendance.student_attendance"
    assert metadata["columns"] == ["date", "day", "timing", "program", "grade", "student_count"]


def test_total_attendance_returns_numeric_value():
    connection = FakeConnection(one={"total_attendance": 169000})
    result = queries.get_total_attendance(connection)

    assert result["data"]["total_attendance"] == 169000
    assert "MAX(student_count)" in connection.cursor_instance.executed


def test_record_count_returns_numeric_value():
    result = queries.get_record_count(FakeConnection(one={"record_count": 6264}))

    assert result["data"]["record_count"] == 6264


def test_date_range_returns_start_and_end_date():
    result = queries.get_date_range(
        FakeConnection(one={"start_date": date(2026, 1, 1), "end_date": date(2026, 12, 31)})
    )

    assert result["data"]["start_date"] == date(2026, 1, 1)
    assert result["data"]["end_date"] == date(2026, 12, 31)


def test_attendance_by_date_uses_parameterized_query():
    connection = FakeConnection(one={"date": date(2026, 5, 24), "total_attendance": 500})
    result = queries.get_attendance_by_date(connection, "2026-05-24")

    assert "WHERE date = %s" in connection.cursor_instance.executed
    assert "MAX(student_count)" in connection.cursor_instance.executed
    assert connection.cursor_instance.params == ("2026-05-24", "2026-05-24")
    assert result["data"]["total_attendance"] == 500


def test_attendance_by_date_range_uses_parameterized_query():
    connection = FakeConnection(
        one={
            "start_date": date(2026, 1, 19),
            "end_date": date(2026, 5, 27),
            "total_attendance": 25000,
        }
    )
    result = queries.get_attendance_by_date_range(
        connection,
        "2026-01-19",
        "2026-05-27",
    )

    assert "WHERE date BETWEEN %s AND %s" in connection.cursor_instance.executed
    assert "MAX(student_count)" in connection.cursor_instance.executed
    assert connection.cursor_instance.params == (
        "2026-01-19",
        "2026-05-27",
        "2026-01-19",
        "2026-05-27",
    )
    assert result["data"]["total_attendance"] == 25000


def test_attendance_by_date_grade_uses_max_snapshot():
    connection = FakeConnection(
        one={
            "date": date(2026, 1, 6),
            "grade": "4th Grade",
            "attendance_count": 52,
        }
    )
    result = queries.get_attendance_by_date_grade(connection, "2026-01-06", "4th Grade")

    assert "MAX(student_count)" in connection.cursor_instance.executed
    assert connection.cursor_instance.params == ("2026-01-06", "4th Grade")
    assert result["data"]["attendance_count"] == 52


def test_attendance_by_date_grade_timing_uses_exact_row():
    connection = FakeConnection(
        one={
            "date": date(2026, 1, 6),
            "grade": "4th Grade",
            "timing": "16:30:00",
            "attendance_count": 45,
        }
    )
    result = queries.get_attendance_by_date_grade_timing(
        connection,
        "2026-01-06",
        "4th Grade",
        "16:30:00",
    )

    assert "student_count AS attendance_count" in connection.cursor_instance.executed
    assert connection.cursor_instance.params == ("2026-01-06", "4th Grade", "16:30:00")
    assert result["data"]["attendance_count"] == 45


def test_top_attendance_day_for_grade_uses_grade_max_by_day():
    connection = FakeConnection(
        one={
            "date": date(2026, 1, 6),
            "grade": "4th Grade",
            "attendance_count": 56,
        }
    )
    result = queries.get_top_attendance_day_for_grade(connection, "4th Grade")

    assert "MAX(student_count)" in connection.cursor_instance.executed
    assert "ORDER BY attendance_count DESC" in connection.cursor_instance.executed
    assert connection.cursor_instance.params == ("4th Grade",)
    assert result["data"]["date"] == date(2026, 1, 6)
    assert result["data"]["attendance_count"] == 56


def test_bottom_program_orders_by_lowest_corrected_total():
    connection = FakeConnection(one={"program": "Modified", "total_attendance": 1200})
    result = queries.get_bottom_program(connection)

    assert "MAX(student_count)" in connection.cursor_instance.executed
    assert "HAVING SUM(max_count) > 0" in connection.cursor_instance.executed
    assert "LOWER(program) <> 'no afterschool'" in connection.cursor_instance.executed
    assert "ORDER BY total_attendance ASC" in connection.cursor_instance.executed
    assert result["data"]["program"] == "Modified"
    assert result["data"]["total_attendance"] == 1200
