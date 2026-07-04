from io import StringIO
import json

import gspread
import pandas as pd
import requests

from core.config import Settings, get_settings
from core.db import execute_sql_file, get_connection, replace_rows
from core.domain_loader import load_domain


REQUEST_TIMEOUT_SECONDS = 30


def google_sheet_export_url(spreadsheet_id, worksheet_gid):
    return (
        f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/export"
        f"?format=csv&gid={worksheet_gid}"
    )


def load_source_data(settings: Settings):
    data_source = settings.data_source.strip().lower()
    if data_source == "excel":
        return pd.read_excel(settings.excel_file_path, header=None)
    if data_source in {"google_sheets", "google_sheets_public"}:
        if not settings.google_sheet_id:
            raise ValueError("GOOGLE_SHEET_ID is required for Google Sheets sources.")
        url = google_sheet_export_url(settings.google_sheet_id, settings.google_sheet_gid)
        response = requests.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
        return pd.read_csv(StringIO(response.text), header=None, dtype=str)
    if data_source == "google_sheets_private":
        if not settings.google_service_account_json:
            raise ValueError("GOOGLE_SERVICE_ACCOUNT_JSON is required for private sheets.")
        credentials = json.loads(settings.google_service_account_json)
        client = gspread.service_account_from_dict(credentials)
        sheet = client.open_by_key(settings.google_sheet_id)
        worksheet = next(
            item for item in sheet.worksheets() if item.id == int(settings.google_sheet_gid)
        )
        return pd.DataFrame(worksheet.get_all_values())
    raise ValueError(f"Unsupported DATA_SOURCE: {settings.data_source}")


def run_pipeline(settings: Settings | None = None):
    active_settings = settings or get_settings()
    domain = load_domain(active_settings.domain)

    raw_data = load_source_data(active_settings)
    rows = domain.transform.transform(raw_data)
    metadata = domain.queries.metadata()
    diagnostics = _attendance_diagnostics(active_settings, raw_data, rows)

    with get_connection(active_settings) as connection:
        execute_sql_file(connection, domain.schema_path)
        replace_rows(
            connection,
            metadata["table_name"],
            metadata["columns"],
            rows,
        )

    return {
        "domain": active_settings.domain,
        "table": metadata["table_name"],
        "row_count": len(rows),
        **diagnostics,
    }


def main():
    result = run_pipeline()
    print(f"Loaded {result['row_count']} rows into {result['table']}")
    print(f"Active data source: {result['data_source']}")
    print(f"Active Excel file path: {result['excel_file_path']}")
    print(f"Raw row count: {result['raw_row_count']}")
    print(f"Transformed row count: {result['transformed_row_count']}")
    print(f"Date range: {result['start_date']} to {result['end_date']}")
    print(f"Corrected total attendance: {result['corrected_total_attendance']:,}")
    print(
        "Corrected top grade: "
        f"{result['top_grade']} ({result['top_grade_total']:,})"
    )


def _attendance_diagnostics(settings: Settings, raw_data, rows):
    if not rows:
        return {
            "data_source": settings.data_source,
            "excel_file_path": str(settings.excel_file_path),
            "raw_row_count": len(raw_data),
            "transformed_row_count": 0,
            "start_date": None,
            "end_date": None,
            "corrected_total_attendance": 0,
            "top_grade": None,
            "top_grade_total": 0,
        }

    df = pd.DataFrame(rows)
    daily_grade_max = df.groupby(["date", "grade"], as_index=False)["student_count"].max()
    by_grade = (
        daily_grade_max.groupby("grade", as_index=False)["student_count"]
        .sum()
        .sort_values("student_count", ascending=False)
    )
    top_grade = by_grade.iloc[0]
    return {
        "data_source": settings.data_source,
        "excel_file_path": str(settings.excel_file_path),
        "raw_row_count": len(raw_data),
        "transformed_row_count": len(rows),
        "start_date": str(df["date"].min()),
        "end_date": str(df["date"].max()),
        "corrected_total_attendance": int(daily_grade_max["student_count"].sum()),
        "top_grade": top_grade["grade"],
        "top_grade_total": int(top_grade["student_count"]),
    }


if __name__ == "__main__":
    main()
