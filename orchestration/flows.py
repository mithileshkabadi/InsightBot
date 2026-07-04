from prefect import flow

from orchestration.tasks import (
    check_api_health_task,
    check_rag_status_task,
    rebuild_rag_index_task,
    run_etl_task,
    validate_postgres_task,
)


@flow(name="attendance-refresh-flow", log_prints=True)
def attendance_refresh_flow():
    etl_result = run_etl_task()
    postgres_result = validate_postgres_task()
    rag_result = rebuild_rag_index_task()
    rag_status_result = check_rag_status_task()
    api_health_result = check_api_health_task()

    return {
        "status": "ok",
        "domain": etl_result["domain"],
        "etl_completed": etl_result["etl_completed"],
        "row_count": postgres_result["row_count"],
        "total_attendance": postgres_result["total_attendance"],
        "start_date": postgres_result["start_date"],
        "end_date": postgres_result["end_date"],
        "rag_rebuilt": rag_result["rag_rebuilt"],
        "rag_document_count": rag_status_result.get("document_count"),
        "api_status": api_health_result.get("status"),
    }


def main():
    result = attendance_refresh_flow()
    print(result)


if __name__ == "__main__":
    main()
