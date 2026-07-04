from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor, execute_values

from core.config import Settings, get_settings


@contextmanager
def get_connection(settings: Settings | None = None):
    active_settings = settings or get_settings()
    connection = psycopg2.connect(
        dbname=active_settings.postgres_db,
        user=active_settings.postgres_user,
        password=active_settings.postgres_password,
        host=active_settings.postgres_host,
        port=active_settings.postgres_port,
    )
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def execute_sql_file(connection, sql_path):
    with open(sql_path, "r", encoding="utf-8") as sql_file:
        with connection.cursor() as cursor:
            cursor.execute(sql_file.read())


def replace_rows(connection, table_name, columns, rows):
    values = [tuple(row[column] for column in columns) for row in rows]
    column_sql = ", ".join(columns)

    with connection.cursor() as cursor:
        cursor.execute(f"TRUNCATE TABLE {table_name} RESTART IDENTITY;")
        if values:
            execute_values(
                cursor,
                f"INSERT INTO {table_name} ({column_sql}) VALUES %s",
                values,
            )


def fetch_all(sql, params=None, settings: Settings | None = None):
    with get_connection(settings) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(sql, params or {})
            return [dict(row) for row in cursor.fetchall()]
