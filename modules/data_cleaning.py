
from pathlib import Path

import numpy as np
import pandas as pd


# ==========================================
# DATA LOADING
# ==========================================

def load_data(file):

    filename = (
        file.name if hasattr(file, "name")
        else str(file)
    )

    extension = Path(filename).suffix.lower()

    if extension == ".csv":
        try:
            return pd.read_csv(file, encoding="utf-8")

        except UnicodeDecodeError:
            if hasattr(file, "seek"):
                file.seek(0)

            return pd.read_csv(file, encoding="latin1")

    elif extension == ".xlsx":
        return pd.read_excel(file, engine="openpyxl")

    raise ValueError("Unsupported file format.")


# ==========================================
# DATASET SUMMARY
# ==========================================

def get_dataset_summary(df):

    return {
        "rows": len(df),
        "columns": len(df.columns),
        "missing_values": int(df.isna().sum().sum()),
        "duplicates": int(df.duplicated().sum()),
        "numeric_columns": len(
            df.select_dtypes(include="number").columns
        ),
        "non_numeric_columns": len(
            df.select_dtypes(exclude="number").columns
        ),
    }


def get_column_summary(df):

    return pd.DataFrame({
        "Column": df.columns,
        "Data Type": df.dtypes.astype(str).values,
        "Missing Values": df.isna().sum().values,
        "Unique Values": df.nunique().values,
        "Missing (%)": (
            df.isna().mean() * 100
        ).round(2).values,
    })


# ==========================================
# DATA VALIDATION
# ==========================================

def is_identifier(column):
    import re
    name = re.sub(r"([a-z])([A-Z])", r"\1 \2", str(column)).lower()
    return bool(re.search(r"\b(id|identifier|postal|zip|phone|code)\b", re.sub(r"_", " ", name)))


def validate_data(df, date_columns=(), numeric_columns=(), dayfirst=False):
    issues = []
    def add(label, checked, invalid):
        issues.append({"Check": label, "Checked Rows": int(checked.sum()),
                       "Invalid Values": int(invalid.sum())})
    for column in df.columns:
        values = df[column]
        present = values.notna()
        if pd.api.types.is_numeric_dtype(values) or column in numeric_columns:
            parsed = pd.to_numeric(values, errors="coerce")
            add(f"{column}: finite numeric values", present,
                present & (parsed.isna() | parsed.isin([np.inf, -np.inf])))
        elif pd.api.types.is_string_dtype(values) or values.dtype == object:
            blank = values.map(lambda x: isinstance(x, str) and not x.strip())
            add(f"{column}: nonblank text", present, blank)
        if column in date_columns:
            parsed = pd.to_datetime(values.astype("string"), format="mixed", errors="coerce", dayfirst=dayfirst, utc=True)
            add(f"{column}: valid dates", present, present & parsed.isna())
    return pd.DataFrame(issues, columns=["Check", "Checked Rows", "Invalid Values"])


# ==========================================
# DATA QUALITY SCORE
# ==========================================

def calculate_quality_score(df):

    if df.empty:
        return {
            "completeness": 0,
            "uniqueness": 0,
            "validity": None,
            "overall": 0,
        }

    total_cells = df.shape[0] * df.shape[1]

    missing = int(df.isna().sum().sum())

    completeness = (
        1 - missing / total_cells
    ) * 100

    uniqueness = (
        1 - df.duplicated().sum() / len(df)
    ) * 100

    checks = validate_data(df)

    total_checks = checks["Checked Rows"].sum()

    if total_checks > 0:

        validity = (
            1 - checks["Invalid Values"].sum()
            / total_checks
        ) * 100

        overall = (
            completeness + uniqueness + validity
        ) / 3

    else:

        validity = None

        overall = (
            completeness + uniqueness
        ) / 2

    return {
        "completeness": round(completeness, 2),
        "uniqueness": round(uniqueness, 2),
        "validity": (
            round(validity, 2)
            if validity is not None
            else None
        ),
        "overall": round(overall, 2),
    }


# ==========================================
# SMART DATA CLEANING
# ==========================================

def clean_data(
    df,
    remove_duplicates=True,
    trim_whitespace=True,
    standardize_dates=True,
    convert_numeric=True,
    missing_strategy="Keep missing values",
    date_columns=(),
    numeric_columns=(),
    dayfirst=False,
):

    cleaned = df.copy(deep=True)

    report = []

    # Trim whitespace and normalize blank strings

    if trim_whitespace:

        changed = 0

        text_columns = cleaned.select_dtypes(
            include=["object", "string"]
        ).columns

        for column in text_columns:

            original = cleaned[column].copy()

            updated = original.map(
                lambda x: x.strip()
                if isinstance(x, str)
                else x
            )

            changed += int(
                (
                    original.notna()
                    & updated.notna()
                    & original.ne(updated)
                ).sum()
            )

            cleaned[column] = updated.replace(
                "", np.nan
            )

        report.append({
            "Operation": "Trim whitespace",
            "Affected": changed,
            "Details": "Text values trimmed",
        })

    # Convert only explicitly selected columns; preserve original dataset.
    if standardize_dates and convert_numeric and set(date_columns) & set(numeric_columns):
        raise ValueError("Select distinct date and numeric columns.")
    for columns, enabled, kind in [(date_columns, standardize_dates, "date"), (numeric_columns, convert_numeric, "numeric")]:
        if not enabled:
            continue
        for column in columns:
            original = cleaned[column]
            if kind == "date":
                converted = pd.to_datetime(original.astype("string"), format="mixed", errors="coerce", dayfirst=dayfirst, utc=True).dt.tz_localize(None)
            else:
                converted = pd.to_numeric(original, errors="coerce").replace([np.inf, -np.inf], np.nan)
            invalid = int((original.notna() & converted.isna()).sum())
            cleaned[column] = converted
            report.append({"Operation": f"Convert {column} to {kind}", "Affected": int(original.notna().sum()), "Details": f"{invalid} invalid values set to missing"})

    # Remove exact duplicate rows

    if remove_duplicates:

        before = len(cleaned)

        cleaned = cleaned.drop_duplicates()

        report.append({
            "Operation": "Remove duplicates",
            "Affected": before - len(cleaned),
            "Details": "Exact duplicate rows removed",
        })

    # Handle missing values

    missing_before = int(
        cleaned.isna().sum().sum()
    )

    if missing_strategy == "Drop rows with missing values":

        cleaned = cleaned.dropna()

    elif missing_strategy == "Fill numeric values with median":

        excluded = {
            "Row ID",
            "Postal Code",
            "Order ID",
            "Customer ID",
            "Product ID",
        }

        for column in cleaned.select_dtypes(
            include="number"
        ).columns:

            if column in excluded or is_identifier(column):
                continue

            median = cleaned[column].replace([np.inf, -np.inf], np.nan).median()

            if pd.notna(median):

                cleaned[column] = (
                    cleaned[column].fillna(median)
                )

    missing_after = int(
        cleaned.isna().sum().sum()
    )

    report.append({
        "Operation": "Missing value treatment",
        "Affected": missing_before - missing_after,
        "Details": missing_strategy,
    })

    cleaned = cleaned.reset_index(drop=True)

    return cleaned, pd.DataFrame(report)


# ==========================================
# OUTLIER DETECTION - IQR METHOD
# ==========================================

def detect_outliers(df):

    results = []

    excluded = {
        "Row ID",
        "Postal Code",
        "Order ID",
        "Customer ID",
        "Product ID",
    }

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns

    for column in numeric_columns:

        if column in excluded or is_identifier(column):
            continue

        values = df[column].replace([np.inf, -np.inf], np.nan).dropna()

        if values.empty:
            continue

        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)

        iqr = q3 - q1

        if iqr == 0:
            continue

        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        outliers = values[
            (values < lower)
            | (values > upper)
        ]

        results.append({
            "Column": column,
            "Lower Bound": round(lower, 2),
            "Upper Bound": round(upper, 2),
            "Outlier Count": len(outliers),
            "Outlier (%)": round(
                len(outliers) / len(values) * 100,
                2,
            ),
        })

    return pd.DataFrame(
        results,
        columns=[
            "Column",
            "Lower Bound",
            "Upper Bound",
            "Outlier Count",
            "Outlier (%)",
        ],
    )
