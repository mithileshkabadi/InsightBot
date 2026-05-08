import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
import gspread
import json
import os
from pathlib import Path

EXCEL_FILE = "StudentData.xlsx"
TABLE_NAME = "student_attendance"
DEFAULT_SPREADSHEET_ID = "1XziWlrq9xNFZsn8Lqumzt0SJXXL6tnWRiOLb3GdcrqM"

ID_COLUMNS = ["Date", "Days", "Timing", "Program"]
GRADE_COLUMNS = ["Kindergarten", "1st Grade", "2nd Grade", "3rd Grade", "4th Grade", "5th Grade"]
REQUIRED_COLUMNS = ID_COLUMNS + GRADE_COLUMNS


def load_excel_file():
    print("Loading Excel file...")

    excel_path = Path(__file__).with_name(EXCEL_FILE)
    if not excel_path.exists():
        raise FileNotFoundError(f"Excel file not found: {excel_path}")

    raw_df = pd.read_excel(excel_path, header=None)
    header_row = find_header_row(raw_df)

    df = pd.read_excel(excel_path, header=header_row)
    df.columns = df.columns.astype(str).str.strip()
    return df.rename(columns={"Kindergarden": "Kindergarten"})


def load_google_sheet():
    spreadsheet_id = os.getenv("GOOGLE_SHEET_ID", DEFAULT_SPREADSHEET_ID)
    worksheet_gid = os.getenv("GOOGLE_SHEET_GID", "0")
    credentials_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")

    if not credentials_file:
        raise ValueError("GOOGLE_SERVICE_ACCOUNT_FILE is required when DATA_SOURCE=google_sheets.")

    validate_google_credentials_file(credentials_file)

    print(f"Loading Google Sheet {spreadsheet_id}...")
    print(f"Using service account credentials: {credentials_file}")

    client = gspread.service_account(filename=credentials_file)
    spreadsheet = client.open_by_key(spreadsheet_id)
    worksheet = find_worksheet(spreadsheet, worksheet_gid)

    rows = worksheet.get_all_values()
    if not rows:
        raise ValueError("Google Sheet is empty.")

    raw_df = pd.DataFrame(rows)
    header_row = find_header_row(raw_df)
    headers = raw_df.iloc[header_row].astype(str).str.strip()
    df = raw_df.iloc[header_row + 1:].copy()
    df.columns = headers
    df = df.replace("", pd.NA).dropna(how="all")

    return df.rename(columns={"Kindergarden": "Kindergarten"})


def validate_google_credentials_file(credentials_file):
    path = Path(credentials_file)
    if not path.exists():
        raise FileNotFoundError(f"Google service account file not found: {path}")

    if path.stat().st_size == 0:
        raise ValueError(f"Google service account file is empty: {path}")

    try:
        with path.open("r", encoding="utf-8") as file:
            credentials = json.load(file)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Google service account file is not valid JSON: {path}") from exc

    required_keys = {"type", "client_email", "private_key", "token_uri"}
    missing_keys = sorted(required_keys - set(credentials))
    if missing_keys:
        raise ValueError(f"Google service account file is missing keys: {missing_keys}")


def find_worksheet(spreadsheet, worksheet_gid):
    try:
        gid = int(worksheet_gid)
    except ValueError as exc:
        raise ValueError(f"GOOGLE_SHEET_GID must be a number, got: {worksheet_gid}") from exc

    for worksheet in spreadsheet.worksheets():
        if worksheet.id == gid:
            return worksheet

    raise ValueError(f"Worksheet with gid={worksheet_gid} was not found in the spreadsheet.")


def find_header_row(raw_df):
    expected_headers = {"Date", "Days", "Timing", "Program"}

    for row_number, row in raw_df.iterrows():
        values = {str(value).strip() for value in row.dropna()}
        if expected_headers.issubset(values):
            return row_number

    raise ValueError("Could not find the Excel header row with Date, Days, Timing, and Program.")


def transform_data(df):
    print("Transforming data...")

    missing_columns = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required Excel columns: {missing_columns}")

    df_long = df.melt(
        id_vars=ID_COLUMNS,
        value_vars=GRADE_COLUMNS,
        var_name="grade",
        value_name="student_count",
    )

    df_long.columns = ["date", "day", "timing", "program", "grade", "student_count"]
    df_long = df_long.dropna(subset=["student_count"])
    df_long["student_count"] = df_long["student_count"].astype(int)

    return df_long


# -------------------------------
# DATABASE CONNECTION
# -------------------------------
def connect_to_database():
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    print(f"Connecting to database at {host}:{port}...")

    return psycopg2.connect(
        dbname=os.getenv("POSTGRES_DB", "ecommerce"),
        user=os.getenv("POSTGRES_USER", "admin"),
        password=os.getenv("POSTGRES_PASSWORD", "admin"),
        host=host,
        port=port,
    )


def load_to_database(df_long):
    rows = list(df_long.itertuples(index=False, name=None))

    with connect_to_database() as conn:
        with conn.cursor() as cursor:
            cursor.execute(f"""
                CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
                    id SERIAL PRIMARY KEY,
                    date DATE,
                    day VARCHAR(20),
                    timing VARCHAR(20),
                    program VARCHAR(50),
                    grade VARCHAR(20),
                    student_count INT
                );
            """)

            # Clear old data
            cursor.execute(f"TRUNCATE TABLE {TABLE_NAME} RESTART IDENTITY;")

            print(f"Inserting {len(rows)} rows...")
            execute_values(
                cursor,
                f"""
                INSERT INTO {TABLE_NAME} (date, day, timing, program, grade, student_count)
                VALUES %s
                """,
                rows,
            )


def main():
    data_source = os.getenv("DATA_SOURCE", "google_sheets")
    print(f"Data source: {data_source}")

    if data_source == "google_sheets":
        df = load_google_sheet()
    elif data_source == "excel":
        df = load_excel_file()
    else:
        raise ValueError(f"Unsupported DATA_SOURCE: {data_source}")

    df_long = transform_data(df)

    print("\nPreview of transformed data:")
    print(df_long.head())

    load_to_database(df_long)
    print("Data loaded successfully!")


# -------------------------------
# RUN
# -------------------------------
if __name__ == "__main__":
    main()
