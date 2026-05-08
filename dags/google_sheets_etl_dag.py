import os
from datetime import datetime

from airflow import DAG
from airflow.operators.bash import BashOperator


ETL_SCHEDULE_CRON = os.getenv("ETL_SCHEDULE_CRON", "0 8,20 * * *")


with DAG(
    dag_id="google_sheets_to_postgres",
    description="Load Google Sheets student attendance data into PostgreSQL.",
    start_date=datetime(2026, 1, 1),
    schedule=ETL_SCHEDULE_CRON,
    catchup=False,
    max_active_runs=1,
    tags=["etl", "google-sheets", "postgres"],
) as dag:
    run_google_sheets_etl = BashOperator(
        task_id="run_google_sheets_etl",
        bash_command="python /opt/airflow/scripts/etl_pipeline.py",
    )
