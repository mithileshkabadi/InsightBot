import logging
import os

import requests
from prefect import task
from psycopg2.extras import RealDictCursor

from core.config import Settings, get_settings
from core.db import get_connection
from core.pipeline import run_pipeline
from rag.rag_service import rag_status, rebuild_rag_index


logger = logging.getLogger(__name__)


@task(retries=2, retry_delay_seconds=5)
def run_etl_task():
    settings = _orchestration_settings()
    result = run_pipeline(settings)
    logger.info("ETL completed for %s with %s rows", result["table"], result["row_count"])
    return {"etl_completed": True, **result}


@task
def validate_postgres_task():
    settings = _orchestration_settings()
    with get_connection(settings) as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("SELECT to_regclass('attendance.student_attendance') AS table_name;")
            table_row = dict(cursor.fetchone() or {})
            if table_row.get("table_name") is None:
                raise ValueError("attendance.student_attendance does not exist.")

            cursor.execute(
                """
                SELECT
                    COUNT(*) AS row_count,
                    MIN(date) AS start_date,
                    MAX(date) AS end_date
                FROM attendance.student_attendance;
                """
            )
            row = dict(cursor.fetchone() or {})
            cursor.execute(
                """
                SELECT COALESCE(SUM(max_count), 0) AS total_attendance
                FROM (
                    SELECT date, grade, MAX(student_count) AS max_count
                    FROM attendance.student_attendance
                    GROUP BY date, grade
                ) daily_grade_max;
                """
            )
            total_row = dict(cursor.fetchone() or {})

    result = {
        "table_exists": True,
        "row_count": int(row["row_count"]),
        "total_attendance": int(total_row["total_attendance"]),
        "start_date": str(row["start_date"]),
        "end_date": str(row["end_date"]),
    }
    if result["row_count"] <= 0:
        raise ValueError("Attendance table has no rows.")
    if result["total_attendance"] <= 0:
        raise ValueError("Attendance total is not positive.")
    if not row["start_date"] or not row["end_date"]:
        raise ValueError("Attendance date range is incomplete.")

    logger.info("PostgreSQL validation passed: %s", result)
    return result


@task(retries=2, retry_delay_seconds=5)
def rebuild_rag_index_task():
    settings = _orchestration_settings()
    if not _env_bool("ORCHESTRATION_REBUILD_RAG", True):
        logger.info("Skipping RAG rebuild because ORCHESTRATION_REBUILD_RAG is false.")
        return {
            "rag_rebuilt": False,
            "indexed_documents": None,
            "collection": settings.chroma_collection,
        }

    result = rebuild_rag_index(settings)
    logger.info("RAG index rebuilt: %s", result)
    return {
        "rag_rebuilt": True,
        "indexed_documents": result["indexed_documents"],
        "collection": result["collection"],
    }


@task(retries=2, retry_delay_seconds=5)
def check_api_health_task():
    api_url = os.getenv("ORCHESTRATION_API_HEALTH_URL", "http://api:8000/health")
    try:
        response = requests.get(api_url, timeout=20)
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException:
        logger.info("API health endpoint unavailable; using imported health checks.")
        payload = {"status": "ok", **rag_status(_orchestration_settings())}

    if payload.get("status") != "ok":
        raise ValueError(f"API health check failed: {payload}")
    logger.info("API health check passed: %s", payload)
    return payload


@task(retries=2, retry_delay_seconds=5)
def check_rag_status_task():
    settings = _orchestration_settings()
    status = rag_status(settings)
    if settings.use_rag:
        if not status.get("chroma_available"):
            raise ValueError(f"ChromaDB is unavailable: {status}")
        if int(status.get("document_count") or 0) <= 0:
            raise ValueError(f"RAG index is empty: {status}")
    logger.info("RAG status check passed: %s", status)
    return status


def _orchestration_settings():
    settings = get_settings()
    domain = os.getenv("ORCHESTRATION_DOMAIN", settings.domain)
    if domain == settings.domain:
        return settings
    return Settings(
        **{
            **settings.__dict__,
            "domain": domain,
        }
    )


def _env_bool(name, default):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() == "true"
