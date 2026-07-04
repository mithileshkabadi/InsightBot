import pandas as pd


ID_COLUMNS = ["Date", "Days", "Timing", "Program"]
GRADE_COLUMNS = [
    "Kindergarten",
    "1st Grade",
    "2nd Grade",
    "3rd Grade",
    "4th Grade",
    "5th Grade",
]
REQUIRED_COLUMNS = ID_COLUMNS + GRADE_COLUMNS


def find_header_row(raw_df):
    expected_headers = {"Date", "Days", "Timing", "Program"}
    for row_number, row in raw_df.iterrows():
        values = {str(value).strip() for value in row.dropna()}
        if expected_headers.issubset(values):
            return row_number
    raise ValueError("Could not find a header row with Date, Days, Timing, and Program.")


def normalize_source_dataframe(raw_df):
    header_row = find_header_row(raw_df)
    headers = raw_df.iloc[header_row].astype(str).str.strip()
    df = raw_df.iloc[header_row + 1 :].copy()
    df.columns = headers
    df = df.replace("", pd.NA).dropna(how="all")
    return df.rename(columns={"Kindergarden": "Kindergarten"})


def transform(raw_df):
    df = normalize_source_dataframe(raw_df)
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required source columns: {missing_columns}")

    df_long = df.melt(
        id_vars=ID_COLUMNS,
        value_vars=GRADE_COLUMNS,
        var_name="grade",
        value_name="student_count",
    )
    df_long.columns = ["date", "day", "timing", "program", "grade", "student_count"]
    df_long["date"] = pd.to_datetime(df_long["date"], errors="coerce")
    df_long["student_count"] = pd.to_numeric(df_long["student_count"], errors="coerce")
    df_long = df_long.dropna(subset=["date", "student_count"])
    df_long["date"] = df_long["date"].dt.date
    df_long["student_count"] = df_long["student_count"].astype(int)

    if df_long.empty:
        raise ValueError("No valid attendance rows remained after transformation.")
    if (df_long["student_count"] < 0).any():
        raise ValueError("student_count cannot contain negative values.")

    return df_long.to_dict("records")
